import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scrapers.base_scraper import BaseScraper


BASE_URL = "https://www.knowafest.com/"
SCRAPE_URL = "https://www.knowafest.com/explore/events"


class KnowafestScraper(BaseScraper):
    source_name = "Knowafest"

    def scrape(self) -> list:
        events = []
        try:
            headers = {"User-Agent": "Mozilla/5.0"}
            resp = requests.get(SCRAPE_URL, headers=headers, timeout=10)
            resp.raise_for_status()

            soup = BeautifulSoup(resp.text, "html.parser")

            cards = soup.select("a.card.card-ghost.card-transition-zoom.h-100")
            print(f"[Knowafest] Found {len(cards)} cards")

            for card in cards:
                try:
                    type_el = card.select_one("span.badge")
                    event_type = type_el.get_text(strip=True) if type_el else "Hackathon"

                    title_el = card.select_one("p.card-text")
                    title = title_el.get_text(strip=True) if title_el else ""
                    if not title:
                        continue

                    city = "India"
                    date = ""
                    first_p = card.select_one("div.card-body > p")
                    if first_p:
                        try:
                            city = first_p.contents[0].strip().replace('"', "") or "India"
                        except Exception:
                            pass
                        span_date = first_p.select_one("span.fs-6.fw-bold.text-primary")
                        if span_date:
                            date = span_date.get_text(strip=True)

                    href = card.get("href", "")
                    link = urljoin(BASE_URL, href)

                    # Normalize event type
                    etype_lower = event_type.lower()
                    if "hack" in etype_lower:
                        event_type = "Hackathon"
                    elif "workshop" in etype_lower:
                        event_type = "Workshop"
                    elif "conference" in etype_lower or "summit" in etype_lower:
                        event_type = "Conference"
                    elif "webinar" in etype_lower:
                        event_type = "Workshop"

                    mode = "online" if "online" in city.lower() else "offline"

                    events.append({
                        "title": title,
                        "description": f"{event_type} happening in {city}",
                        "type": event_type,
                        "tags": [event_type, "India", "College", "Students"],
                        "city": city,
                        "mode": mode,
                        "registration_deadline": date,
                        "event_date": date,
                        "registration_link": link,
                        "source_id": f"knowafest_{abs(hash(title))}",
                        "organizer": "Knowafest"
                    })
                except Exception:
                    continue

        except Exception as e:
            print(f"[Knowafest] Error: {e}")

        print(f"[Knowafest] Total collected: {len(events)}")
        return events
