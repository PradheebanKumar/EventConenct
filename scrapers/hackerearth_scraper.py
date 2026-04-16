import requests
from bs4 import BeautifulSoup
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scrapers.base_scraper import BaseScraper
import re


class HackerEarthScraper(BaseScraper):
    source_name = "HackerEarth"

    # Only working URLs (field-specific ones return 404)
    CATEGORY_URLS = [
        "https://www.hackerearth.com/challenges/hackathon/",
        "https://www.hackerearth.com/challenges/competitive/",
    ]

    def scrape(self) -> list:
        events = []
        seen_titles = set()

        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0",
            "Accept": "text/html,application/xhtml+xml,*/*",
            "Accept-Language": "en-US,en;q=0.9",
        }

        for url in self.CATEGORY_URLS:
            try:
                resp = requests.get(url, headers=headers, timeout=15)
                if resp.status_code != 200:
                    print(f"[HackerEarth] {url} → {resp.status_code}")
                    continue

                soup = BeautifulSoup(resp.text, "html.parser")

                # Try all known card selectors
                cards = (
                    soup.select(".challenge-card-modern") or
                    soup.select(".challenge-card") or
                    soup.select(".hackathon-card") or
                    soup.select("[class*='challenge-card']") or
                    soup.select("[class*='hackathon']") or
                    soup.select(".card") or
                    []
                )

                print(f"[HackerEarth] {url.split('/')[-2] or 'main'}: {len(cards)} cards")

                for card in cards:
                    try:
                        # Try every text-bearing element for title
                        title = ""
                        for sel in [".challenge-name", ".hackathon-title", "h4", "h3", "h2",
                                    "[class*='title']", "[class*='name']", "[class*='heading']",
                                    "strong", "b", "p"]:
                            el = card.select_one(sel)
                            if el:
                                t = el.get_text(strip=True)
                                if t and len(t) > 5 and len(t) < 150:
                                    title = t
                                    break

                        # Fallback: use all text from card
                        if not title:
                            all_text = card.get_text(separator=" ", strip=True)
                            if all_text and len(all_text) > 5:
                                title = all_text[:100].strip()

                        if not title or title in seen_titles:
                            continue
                        seen_titles.add(title)

                        link_el = card.select_one("a[href]")
                        link = link_el["href"] if link_el else ""
                        if link and not link.startswith("http"):
                            link = f"https://www.hackerearth.com{link}"

                        # Date
                        date_el = (
                            card.select_one("[class*='date']") or
                            card.select_one("[class*='deadline']") or
                            card.select_one("time")
                        )
                        deadline = ""
                        if date_el:
                            date_text = date_el.get_text(strip=True)
                            m = re.search(r"(\d{1,2})\s+(\w+)\s+(\d{4})", date_text)
                            if m:
                                try:
                                    from datetime import datetime
                                    deadline = datetime.strptime(
                                        f"{m.group(1)} {m.group(2)} {m.group(3)}", "%d %B %Y"
                                    ).strftime("%Y-%m-%d")
                                except Exception:
                                    deadline = ""

                        # Tags based on which URL we scraped from
                        tags = ["HackerEarth", "India", "Students"]
                        if "data-science" in url:
                            tags.append("Data Science")
                        elif "machine-learning" in url:
                            tags.append("Machine Learning")
                        elif "web-development" in url:
                            tags.append("Web Development")
                        elif "artificial-intelligence" in url:
                            tags.append("AI")

                        events.append({
                            "title": title,
                            "description": f"HackerEarth Hackathon — {title}",
                            "type": "Hackathon",
                            "tags": tags,
                            "city": "Online",
                            "mode": "online",
                            "registration_deadline": deadline,
                            "event_date": deadline,
                            "registration_link": link or "https://www.hackerearth.com/challenges/hackathon/",
                            "source_id": f"he_{abs(hash(title))}",
                            "organizer": "HackerEarth"
                        })

                    except Exception:
                        continue

            except Exception as e:
                print(f"[HackerEarth] URL error {url}: {e}")
                continue

        print(f"[HackerEarth] Total collected: {len(events)}")
        return events
