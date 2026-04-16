import requests
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scrapers.base_scraper import BaseScraper
from datetime import datetime, timezone


class CodeforcesScraper(BaseScraper):
    source_name = "Codeforces"

    def scrape(self) -> list:
        events = []
        try:
            resp = requests.get(
                "https://codeforces.com/api/contest.list",
                headers={"User-Agent": "Mozilla/5.0"},
                timeout=15
            )

            if resp.status_code != 200:
                print(f"[Codeforces] Status: {resp.status_code}")
                return []

            data = resp.json()
            if data.get("status") != "OK":
                print(f"[Codeforces] API error: {data.get('comment')}")
                return []

            contests = data.get("result", [])
            # Only get upcoming contests (phase == BEFORE)
            upcoming = [c for c in contests if c.get("phase") == "BEFORE"]
            print(f"[Codeforces] Got {len(upcoming)} upcoming contests")

            for c in upcoming:
                try:
                    title = c.get("name", "").strip()
                    if not title:
                        continue

                    start_ts = c.get("startTimeSeconds", 0)
                    deadline = ""
                    if start_ts:
                        dt = datetime.fromtimestamp(start_ts, tz=timezone.utc)
                        deadline = dt.strftime("%Y-%m-%d")

                    duration_h = c.get("durationSeconds", 0) // 3600
                    duration_m = (c.get("durationSeconds", 0) % 3600) // 60
                    duration_str = f"{duration_h}h {duration_m}m" if duration_m else f"{duration_h}h"

                    contest_type = c.get("type", "CF")
                    tags = ["Competitive Programming", "Codeforces", "Algorithms", "Student"]
                    if "Div. 1" in title:
                        tags.append("Advanced")
                    elif "Div. 2" in title or "Div. 3" in title:
                        tags.append("Intermediate")
                    elif "Div. 4" in title or "Educational" in title:
                        tags.append("Beginner Friendly")
                    if "ICPC" in title:
                        tags.append("ICPC")

                    events.append({
                        "title": title,
                        "description": f"Codeforces competitive programming contest. Type: {contest_type} | Duration: {duration_str}",
                        "type": "Competition",
                        "tags": tags,
                        "city": "Online",
                        "mode": "online",
                        "registration_deadline": deadline,
                        "event_date": deadline,
                        "registration_link": f"https://codeforces.com/contest/{c.get('id', '')}",
                        "source_id": f"cf_{c.get('id', '')}",
                        "organizer": "Codeforces"
                    })
                except Exception as ex:
                    print(f"[Codeforces] Item error: {ex}")
                    continue

        except Exception as e:
            print(f"[Codeforces] Scraper error: {e}")

        print(f"[Codeforces] Total collected: {len(events)}")
        return events
