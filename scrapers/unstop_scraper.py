import requests
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scrapers.base_scraper import BaseScraper
import time


class UnstopScraper(BaseScraper):
    source_name = "Unstop"

    # Apify actor for Unstop hackathon scraper (internal ID from console URL)
    APIFY_ACTOR_ID = os.getenv("APIFY_ACTOR_ID", "")

    def scrape(self) -> list:
        events = []
        token = os.getenv("APIFY_TOKEN", "")

        if not token:
            print("[Unstop] APIFY_TOKEN not set in .env — skipping")
            print("[Unstop] Get free token at: https://apify.com → Settings → API tokens")
            return []

        try:
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {token}"
            }

            # Start the actor run synchronously and get results
            print("[Unstop] Starting Apify actor run...")
            run_resp = requests.post(
                f"https://api.apify.com/v2/acts/{self.APIFY_ACTOR_ID}/run-sync-get-dataset-items",
                json={
                    "maxItems": 50,
                    "status": "open"
                },
                headers=headers,
                timeout=120  # Apify runs take time
            )

            if run_resp.status_code not in (200, 201):
                print(f"[Unstop] Apify returned {run_resp.status_code}: {run_resp.text[:200]}")
                return []

            items = run_resp.json()
            if isinstance(items, dict):
                items = items.get("items") or items.get("data") or []

            print(f"[Unstop] Apify returned {len(items)} hackathons")

            for item in items:
                try:
                    if not isinstance(item, dict):
                        continue

                    title = (
                        item.get("title") or item.get("name") or
                        item.get("hackathon_name") or item.get("competition_name") or ""
                    )
                    if not title:
                        continue

                    link = item.get("url") or item.get("link") or item.get("registration_link") or ""
                    if not link:
                        slug = item.get("slug") or item.get("seo_url") or ""
                        link = f"https://unstop.com/{slug}" if slug else "https://unstop.com/hackathons"

                    deadline = ""
                    for field in ["deadline", "end_date", "registration_deadline", "last_date"]:
                        val = item.get(field)
                        if val:
                            deadline = str(val)[:10]
                            break

                    tags = ["India", "Students", "Unstop"]
                    t = title.lower()
                    if "ai" in t or "ml" in t or "machine learning" in t:
                        tags.append("AI")
                    if "web" in t or "app" in t:
                        tags.append("Web Development")
                    if "data" in t:
                        tags.append("Data Science")
                    if "cyber" in t or "security" in t:
                        tags.append("Cybersecurity")
                    if "finance" in t or "fintech" in t:
                        tags.append("Fintech")

                    raw_type = str(item.get("type") or "hackathon").lower()
                    if "hack" in raw_type:
                        event_type = "Hackathon"
                    elif "workshop" in raw_type:
                        event_type = "Workshop"
                    elif "compet" in raw_type:
                        event_type = "Competition"
                    else:
                        event_type = "Hackathon"

                    events.append({
                        "title": title,
                        "description": (
                            item.get("description") or item.get("tagline") or
                            f"{event_type} on Unstop"
                        ),
                        "type": event_type,
                        "tags": tags,
                        "city": item.get("city") or item.get("location") or "India",
                        "mode": item.get("mode") or "online",
                        "registration_deadline": deadline,
                        "event_date": deadline,
                        "registration_link": link,
                        "source_id": f"unstop_{item.get('id') or abs(hash(title))}",
                        "organizer": (
                            item.get("organisation") or item.get("organizer") or
                            item.get("org_name") or ""
                        )
                    })

                except Exception as ex:
                    print(f"[Unstop] Item error: {ex}")
                    continue

        except requests.Timeout:
            print("[Unstop] Apify actor timed out — try again later")
        except Exception as e:
            print(f"[Unstop] Error: {e}")

        print(f"[Unstop] Total collected: {len(events)}")
        return events
