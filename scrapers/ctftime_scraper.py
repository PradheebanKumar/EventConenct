import requests
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scrapers.base_scraper import BaseScraper
from datetime import datetime, timezone


class CTFtimeScraper(BaseScraper):
    source_name = "CTFtime"

    def scrape(self) -> list:
        events = []
        try:
            # Get current timestamp and 6 months ahead
            now = int(datetime.now(timezone.utc).timestamp())
            six_months = now + (180 * 24 * 60 * 60)

            resp = requests.get(
                "https://ctftime.org/api/v1/events/",
                params={
                    "limit": 100,
                    "start": now,
                    "finish": six_months
                },
                headers={
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
                    "Accept": "application/json"
                },
                timeout=15
            )

            if resp.status_code != 200:
                print(f"[CTFtime] Status: {resp.status_code}")
                return []

            raw_events = resp.json()
            print(f"[CTFtime] Got {len(raw_events)} events")

            for e in raw_events:
                try:
                    # Parse start date for deadline
                    start_str = e.get("start", "")
                    deadline = ""
                    if start_str:
                        try:
                            dt = datetime.fromisoformat(start_str.replace("Z", "+00:00"))
                            deadline = dt.strftime("%Y-%m-%d")
                        except Exception:
                            deadline = start_str[:10]

                    # Format info
                    fmt = e.get("format", "")
                    weight = e.get("weight", 0)

                    desc = f"CTF Competition — Format: {fmt}"
                    if weight:
                        desc += f" | Rating weight: {weight}"

                    # Location
                    location = e.get("location", "")
                    city = location if location else "Online"
                    mode = "offline" if location else "online"

                    # Organizers
                    organizers = e.get("organizers", [])
                    organizer_name = organizers[0].get("name", "") if organizers else ""

                    events.append({
                        "title": e.get("title", "").strip(),
                        "description": desc,
                        "type": "Competition",
                        "tags": ["Cybersecurity", "CTF", "Hacking", fmt] if fmt else ["Cybersecurity", "CTF"],
                        "city": city,
                        "mode": mode,
                        "registration_deadline": deadline,
                        "event_date": deadline,
                        "registration_link": e.get("url", ""),
                        "source_id": f"ctftime_{e.get('id', '')}",
                        "organizer": organizer_name,
                        "participants": e.get("participants", 0)
                    })
                except Exception as ex:
                    print(f"[CTFtime] Error parsing event: {ex}")
                    continue

        except Exception as e:
            print(f"[CTFtime] Scraper error: {e}")

        print(f"[CTFtime] Total collected: {len(events)}")
        return events
