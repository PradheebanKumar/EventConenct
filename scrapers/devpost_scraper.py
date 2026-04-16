import requests
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scrapers.base_scraper import BaseScraper
from datetime import datetime


class DevpostScraper(BaseScraper):
    source_name = "Devpost"

    def scrape(self) -> list:
        events = []
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "application/json"
        }

        for page in range(1, 11):  # Fetch 10 pages = ~200 hackathons
            try:
                resp = requests.get(
                    "https://devpost.com/api/hackathons",
                    params={
                        "challenge_filter": "recent",
                        "order_by": "deadline",
                        "status[]": "open",
                        "page": page
                    },
                    headers=headers,
                    timeout=15
                )

                if resp.status_code != 200:
                    print(f"[Devpost] Page {page} returned status {resp.status_code}")
                    break

                data = resp.json()
                hackathons = data.get("hackathons", [])

                if not hackathons:
                    break

                print(f"[Devpost] Page {page}: {len(hackathons)} hackathons")

                for h in hackathons:
                    # Parse deadline from submission_period_dates
                    # Format: "April 1, 2025 - May 15, 2025"
                    deadline = ""
                    if h.get("submission_period_dates"):
                        try:
                            end_part = h["submission_period_dates"].split(" - ")[-1].strip()
                            deadline = datetime.strptime(end_part, "%B %d, %Y").strftime("%Y-%m-%d")
                        except Exception:
                            deadline = ""

                    # Location
                    loc = h.get("displayed_location", {})
                    city = loc.get("location", "Online") if loc else "Online"

                    # Tags from themes
                    tags = [t.get("name", "") for t in h.get("themes", []) if t.get("name")]

                    # Prize
                    prize = h.get("prize_amount", "")

                    # Description
                    desc = h.get("tagline", "")
                    if prize:
                        desc = f"{desc} | Prize: {prize}" if desc else f"Prize: {prize}"

                    events.append({
                        "title": h.get("title", "").strip(),
                        "description": desc,
                        "type": "Hackathon",
                        "tags": tags,
                        "city": city,
                        "mode": "online" if city == "Online" else "hybrid",
                        "registration_deadline": deadline,
                        "event_date": deadline,
                        "registration_link": h.get("url", ""),
                        "source_id": f"devpost_{h.get('id', '')}",
                        "organizer": h.get("organization_name", ""),
                        "participants": h.get("registrations_count", 0)
                    })

            except Exception as e:
                print(f"[Devpost] Page {page} error: {e}")
                break

        print(f"[Devpost] Total collected: {len(events)}")
        return events
