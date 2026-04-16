import requests
from bs4 import BeautifulSoup
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scrapers.base_scraper import BaseScraper
import re
import json


class DevfolioScraper(BaseScraper):
    source_name = "Devfolio"

    def scrape(self) -> list:
        events = []
        try:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0",
                "Accept": "text/html,application/xhtml+xml,*/*",
                "Accept-Language": "en-US,en;q=0.9",
            }

            # Scrape Devfolio hackathons explore page
            resp = requests.get(
                "https://devfolio.co/hackathons",
                headers=headers,
                timeout=20
            )

            if resp.status_code != 200:
                print(f"[Devfolio] Status: {resp.status_code}")
                return []

            soup = BeautifulSoup(resp.text, "html.parser")

            # Try to find JSON state embedded in Next.js __NEXT_DATA__ script
            next_data_el = soup.find("script", {"id": "__NEXT_DATA__"})
            if next_data_el:
                try:
                    next_data = json.loads(next_data_el.string)
                    # Navigate the Next.js props tree to find hackathons
                    page_props = (
                        next_data.get("props", {})
                        .get("pageProps", {})
                    )
                    hackathons = (
                        page_props.get("hackathons") or
                        page_props.get("data", {}).get("hackathons") or
                        page_props.get("initialData", {}).get("hackathons") or
                        []
                    )
                    if isinstance(hackathons, dict):
                        hackathons = hackathons.get("edges") or hackathons.get("results") or []
                    if hackathons:
                        print(f"[Devfolio] Found {len(hackathons)} from __NEXT_DATA__")
                        for h in hackathons:
                            node = h.get("node", h) if isinstance(h, dict) else {}
                            self._parse_and_append(node, events)
                        if events:
                            print(f"[Devfolio] Total collected: {len(events)}")
                            return events
                except Exception as je:
                    print(f"[Devfolio] __NEXT_DATA__ parse error: {je}")

            # Fallback: scrape HTML cards
            cards = (
                soup.select("[class*='HackathonCard']") or
                soup.select("[class*='hackathon-card']") or
                soup.select("[class*='EventCard']") or
                soup.select("a[href*='/hackathons/']") or
                []
            )
            print(f"[Devfolio] HTML cards found: {len(cards)}")

            seen = set()
            for card in cards:
                try:
                    title_el = (
                        card.select_one("h3") or card.select_one("h4") or
                        card.select_one("[class*='title']") or card.select_one("[class*='name']")
                    )
                    if not title_el:
                        continue
                    title = title_el.get_text(strip=True)
                    if not title or title in seen:
                        continue
                    seen.add(title)

                    href = card.get("href") or (card.select_one("a") or {}).get("href", "")
                    link = f"https://devfolio.co{href}" if href and not href.startswith("http") else href or "https://devfolio.co/hackathons"

                    date_el = card.select_one("[class*='date']") or card.select_one("time")
                    deadline = date_el.get_text(strip=True)[:10] if date_el else ""

                    events.append({
                        "title": title,
                        "description": f"Hackathon on Devfolio — {title}",
                        "type": "Hackathon",
                        "tags": ["India", "Students", "Devfolio"],
                        "city": "India",
                        "mode": "online",
                        "registration_deadline": deadline,
                        "event_date": deadline,
                        "registration_link": link,
                        "source_id": f"devfolio_{abs(hash(title))}",
                        "organizer": "Devfolio"
                    })
                except Exception:
                    continue

        except Exception as e:
            print(f"[Devfolio] Scraper error: {e}")

        print(f"[Devfolio] Total collected: {len(events)}")
        return events

    def _parse_and_append(self, node: dict, events: list):
        try:
            title = node.get("name") or node.get("title") or ""
            if not title:
                return
            slug = node.get("slug") or ""
            link = f"https://devfolio.co/{slug}" if slug else "https://devfolio.co/hackathons"
            deadline = ""
            for f in ["endsAt", "ends_at", "submissionEnd", "end_date"]:
                v = node.get(f)
                if v:
                    deadline = str(v)[:10]
                    break
            tags = ["India", "Students", "Devfolio"]
            themes = node.get("themes") or node.get("tags") or []
            for t in themes:
                name = t.get("name") if isinstance(t, dict) else t
                if name:
                    tags.append(name)
            events.append({
                "title": title,
                "description": node.get("tagline") or f"Hackathon on Devfolio — {title}",
                "type": "Hackathon",
                "tags": tags,
                "city": node.get("city") or "India",
                "mode": "online" if node.get("isOnline") else "offline",
                "registration_deadline": deadline,
                "event_date": deadline,
                "registration_link": link,
                "source_id": f"devfolio_{node.get('id') or abs(hash(title))}",
                "organizer": node.get("organization") or ""
            })
        except Exception:
            pass
