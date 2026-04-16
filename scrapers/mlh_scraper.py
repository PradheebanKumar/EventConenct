import requests
from bs4 import BeautifulSoup
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scrapers.base_scraper import BaseScraper
from datetime import datetime
from urllib.parse import urlparse, parse_qs, unquote_plus
import re


class MLHScraper(BaseScraper):
    source_name = "MLH"

    def scrape(self) -> list:
        events = []
        try:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0",
                "Accept": "text/html,application/xhtml+xml",
                "Accept-Language": "en-US,en;q=0.9"
            }

            resp = requests.get(
                "https://mlh.io/seasons/2025/events",
                headers=headers,
                timeout=20
            )

            if resp.status_code != 200:
                print(f"[MLH] Status: {resp.status_code}")
                return []

            soup = BeautifulSoup(resp.text, "html.parser")

            # MLH uses JS rendering but the links are present in HTML
            # Each event is an <a> tag with utm_source=mlh and utm_content=Event+Name
            all_links = soup.find_all("a", href=True)
            event_links = [
                a for a in all_links
                if "utm_source=mlh" in a.get("href", "") and "utm_content=" in a.get("href", "")
            ]

            print(f"[MLH] Found {len(event_links)} event links")

            seen = set()
            for a in event_links:
                try:
                    href = a["href"]
                    parsed = urlparse(href)
                    params = parse_qs(parsed.query)

                    # Title from utm_content
                    title = unquote_plus(params.get("utm_content", [""])[0])
                    if not title or title in seen:
                        continue
                    seen.add(title)

                    # Clean registration URL (remove utm params)
                    base_url = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"

                    # Extract text from link — format: "CityEventNameMON DD - DDCity,Country"
                    full_text = a.get_text(separator=" ", strip=True)

                    # Parse date — look for pattern like "JUN 27 - 29" or "JUN 13 - 19"
                    deadline = ""
                    date_match = re.search(
                        r"(JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)\s+(\d+)\s*[-–]\s*(\d+)",
                        full_text.upper()
                    )
                    if date_match:
                        month = date_match.group(1)
                        end_day = date_match.group(3)
                        year = "2025"
                        try:
                            deadline = datetime.strptime(
                                f"{month} {end_day} {year}", "%b %d %Y"
                            ).strftime("%Y-%m-%d")
                        except Exception:
                            deadline = ""

                    # Location — look for "Everywhere, Worldwide" or "Digital" for online
                    location = "Online"
                    mode = "online"
                    if "everywhere" in full_text.lower() or "worldwide" in full_text.lower() or "digital" in full_text.lower():
                        location = "Online / Worldwide"
                        mode = "online"
                    else:
                        # Try to get location from text after the date
                        loc_match = re.search(
                            r"(JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)\s+\d+\s*[-–]\s*\d+\s*(.+)",
                            full_text, re.IGNORECASE
                        )
                        if loc_match:
                            location = loc_match.group(2).strip().rstrip(",").strip()
                        mode = "offline"

                    events.append({
                        "title": title,
                        "description": f"Official MLH member hackathon — {location}",
                        "type": "Hackathon",
                        "tags": ["Student", "MLH", "Hackathon", "Beginner Friendly"],
                        "city": location,
                        "mode": mode,
                        "registration_deadline": deadline,
                        "event_date": deadline,
                        "registration_link": base_url,
                        "source_id": f"mlh_{abs(hash(title))}",
                        "organizer": "Major League Hacking"
                    })

                except Exception as ex:
                    print(f"[MLH] Error parsing link: {ex}")
                    continue

        except Exception as e:
            print(f"[MLH] Scraper error: {e}")

        print(f"[MLH] Total collected: {len(events)}")
        return events
