import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scrapers.devpost_scraper import DevpostScraper
from scrapers.ctftime_scraper import CTFtimeScraper
from scrapers.mlh_scraper import MLHScraper
from scrapers.unstop_scraper import UnstopScraper
from scrapers.codeforces_scraper import CodeforcesScraper
from scrapers.devfolio_scraper import DevfolioScraper
from scrapers.hackerearth_scraper import HackerEarthScraper
from scrapers.knowafest_scraper import KnowafestScraper
from database import events_col
from datetime import datetime


def _normalize_event(event: dict) -> dict:
    """Ensure every event has all required fields with proper defaults."""
    event.setdefault("title", "")
    event.setdefault("description", "No description available")
    event.setdefault("type", "Event")
    event.setdefault("tags", [])
    event.setdefault("city", "Online")
    event.setdefault("mode", "online")
    event.setdefault("registration_deadline", "")
    event.setdefault("event_date", "")
    event.setdefault("registration_link", "")
    event.setdefault("organizer", "")
    event.setdefault("source", "Unknown")
    event.setdefault("is_active", True)
    event.setdefault("deadline_passed", False)
    event.setdefault("save_count", 0)
    event.setdefault("scraped_at", datetime.utcnow().isoformat())
    event.setdefault("archived_at", None)

    # Clean up nulls
    if not event["title"]:
        return None
    if not event["description"]:
        event["description"] = f"{event['type']} from {event.get('source', 'Unknown')}"
    if not isinstance(event["tags"], list):
        event["tags"] = []
    event["tags"] = [t for t in event["tags"] if t and isinstance(t, str)]

    # Validate deadline format
    dl = event.get("registration_deadline", "")
    if dl and len(dl) >= 10:
        event["registration_deadline"] = dl[:10]
        event["event_date"] = event.get("event_date", dl)[:10]
        try:
            deadline_dt = datetime.strptime(dl[:10], "%Y-%m-%d")
            event["deadline_passed"] = deadline_dt < datetime.utcnow()
            event["is_active"] = not event["deadline_passed"]
        except Exception:
            pass
    else:
        event["registration_deadline"] = ""
        event["event_date"] = ""

    return event


async def _is_duplicate(event: dict) -> bool:
    """Check if event already exists by source_id OR by exact title match."""
    # Check by source_id first (fastest)
    if await events_col.find_one({"source_id": event["source_id"]}):
        return True
    # Check by title (case-insensitive) to catch same event from different scrapers
    title = event.get("title", "").strip()
    if title and await events_col.find_one({"title": {"$regex": f"^{title}$", "$options": "i"}}):
        return True
    return False


async def run_all_scrapers():
    print(f"[Scraper] Starting scrape run at {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC")

    scrapers = [
        DevpostScraper(),
        CTFtimeScraper(),
        MLHScraper(),
        UnstopScraper(),
        CodeforcesScraper(),
        DevfolioScraper(),
        HackerEarthScraper(),
        KnowafestScraper(),
    ]

    new_count = 0
    updated_count = 0
    skipped_count = 0

    for scraper in scrapers:
        try:
            events = scraper.run()
            print(f"[{scraper.source_name}] Collected {len(events)} events")

            for event in events:
                try:
                    # Normalize — skip if invalid
                    event = _normalize_event(event)
                    if not event:
                        continue

                    # Check for existing by source_id
                    existing = await events_col.find_one({"source_id": event["source_id"]})

                    if existing:
                        # Update deadline info only
                        await events_col.update_one(
                            {"source_id": event["source_id"]},
                            {"$set": {
                                "registration_deadline": event.get("registration_deadline", ""),
                                "event_date": event.get("event_date", ""),
                                "deadline_passed": event.get("deadline_passed", False),
                                "is_active": event.get("is_active", True),
                                "scraped_at": datetime.utcnow().isoformat()
                            }}
                        )
                        updated_count += 1
                    else:
                        # Check title duplicate before inserting
                        title = event.get("title", "").strip()
                        title_exists = await events_col.find_one(
                            {"title": {"$regex": f"^{title}$", "$options": "i"}}
                        ) if title else None

                        if title_exists:
                            skipped_count += 1
                            continue

                        result = await events_col.insert_one(event)
                        new_count += 1

                        # Notify matched users
                        try:
                            event["_id"] = result.inserted_id
                            from notifier import notify_matched_users
                            await notify_matched_users(event)
                        except Exception as ne:
                            print(f"[Notifier] Error: {ne}")

                except Exception as db_err:
                    print(f"[{scraper.source_name}] DB error: {db_err}")
                    continue

        except Exception as e:
            print(f"[{scraper.source_name}] Manager error: {e}")

    print(f"[Scraper] Done — New: {new_count}, Updated: {updated_count}, Skipped (duplicates): {skipped_count}")

    # Refresh recommendation cache
    try:
        from recommender import refresh_cache
        await refresh_cache()
    except Exception as e:
        print(f"[Cache] Refresh error: {e}")
