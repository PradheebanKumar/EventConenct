import requests
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scrapers.base_scraper import BaseScraper
from datetime import datetime


class TopcoderScraper(BaseScraper):
    source_name = "Topcoder"

    def scrape(self) -> list:
        events = []
        try:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Accept": "application/json"
            }

            resp = requests.get(
                "https://api.topcoder.com/v5/challenges",
                params={
                    "status": "Active",
                    "perPage": 50,
                    "page": 1,
                    "sortBy": "endDate",
                    "sortOrder": "asc"
                },
                headers=headers,
                timeout=15
            )

            if resp.status_code != 200:
                print(f"[Topcoder] Status: {resp.status_code}")
                return []

            challenges = resp.json()
            if not isinstance(challenges, list):
                challenges = challenges.get("result", challenges.get("challenges", []))

            print(f"[Topcoder] Got {len(challenges)} challenges")

            for c in challenges:
                try:
                    if not isinstance(c, dict):
                        continue

                    title = c.get("name") or c.get("title") or ""
                    if not title:
                        continue

                    # Deadline
                    deadline = ""
                    for field in ["submissionEndDate", "endDate", "registrationEndDate"]:
                        val = c.get(field)
                        if val:
                            deadline = str(val)[:10]
                            break

                    # Type/track
                    track = c.get("track") or c.get("type") or "Development"
                    tags = c.get("tags") or c.get("skills") or []
                    if isinstance(tags, list):
                        tags = [t if isinstance(t, str) else t.get("name", "") for t in tags]
                    else:
                        tags = []
                    tags = [t for t in tags if t]
                    tags.extend(["Topcoder", "Competition", track])

                    prize_sets = c.get("prizeSets") or []
                    prize = ""
                    for ps in prize_sets:
                        if isinstance(ps, dict) and ps.get("type") == "placement":
                            prizes = ps.get("prizes", [])
                            if prizes:
                                total = sum(p.get("value", 0) for p in prizes)
                                if total:
                                    prize = f"${total:,.0f}"
                                    break

                    desc = c.get("description") or c.get("detailedRequirements") or f"Topcoder {track} challenge"
                    if len(desc) > 200:
                        desc = desc[:200] + "..."
                    if prize:
                        desc = f"{desc} | Prize: {prize}"

                    link = c.get("url") or f"https://www.topcoder.com/challenges/{c.get('id', '')}"

                    events.append({
                        "title": title,
                        "description": desc,
                        "type": "Competition",
                        "tags": tags,
                        "city": "Online",
                        "mode": "online",
                        "registration_deadline": deadline,
                        "event_date": deadline,
                        "registration_link": link,
                        "source_id": f"topcoder_{c.get('id') or abs(hash(title))}",
                        "organizer": "Topcoder"
                    })

                except Exception as ex:
                    print(f"[Topcoder] Item error: {ex}")
                    continue

        except Exception as e:
            print(f"[Topcoder] Scraper error: {e}")

        print(f"[Topcoder] Total collected: {len(events)}")
        return events
