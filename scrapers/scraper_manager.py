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


def _classify_organizer(event: dict) -> str:
    """Classify events by organizing institution type based on title + organizer."""
    text = f"{event.get('title', '')} {event.get('organizer', '')} {event.get('description', '')}".lower()

    # IIT keywords
    iit_keywords = ["iit ", "iit-", "iitb", "iitd", "iitm", "iitk", "iitr", "iitg", "iitkgp",
                    "indian institute of technology", "techfest", "shaastra", "mood indigo",
                    "inter iit", "iit bombay", "iit delhi", "iit madras", "iit kanpur",
                    "iit roorkee", "iit kharagpur", "iit guwahati", "iit hyderabad",
                    "iit bhu", "iit tirupati", "iit palakkad", "iit dharwad"]
    if any(k in text for k in iit_keywords):
        return "IIT"

    # NIT keywords
    nit_keywords = ["nit ", "nit-", "national institute of technology", "trichy nit",
                    "nit trichy", "nit warangal", "nit surathkal", "nit calicut",
                    "nit rourkela", "nit silchar", "nit durgapur", "nitc", "nitw", "nitr",
                    "nitt", "pragyan", "technitya", "nitk", "nitmz", "nitdelhi"]
    if any(k in text for k in nit_keywords):
        return "NIT"

    # Other top Indian institutes
    indian_institute_keywords = ["iisc", "indian institute of science", "bits pilani", "bitspilani",
                                  "vit ", "vit-", "srm ", "anna university", "amrita", "manipal",
                                  "tce ", "tce-", "thiagarajar", "sastra", "psg tech", "psgtech",
                                  "coimbatore", "jadavpur", "iiit ", "iiit-", "indian institute of information",
                                  "ism dhanbad", "nifft", "mit manipal", "lpu ", "jntu"]
    if any(k in text for k in indian_institute_keywords):
        return "Indian College"

    # Foreign university keywords
    foreign_keywords = ["mit ", "stanford", "harvard", "oxford", "cambridge", "carnegie mellon",
                        "berkeley", "columbia", "yale", "princeton", "caltech", "eth zurich",
                        "imperial college", "ucl ", "nyu ", "cornell", "duke ", "michigan",
                        "georgia tech", "waterloo", "toronto university", "mcgill", "nus ", "ntu ",
                        "university of", "tum ", "epfl ", "delft", "melbourne university"]
    if any(k in text for k in foreign_keywords):
        return "Foreign"

    # Industry / Big Tech
    industry_keywords = ["google", "microsoft", "amazon", "meta ", "facebook", "apple ", "netflix",
                         "uber ", "flipkart", "samsung", "oracle", "ibm ", "cisco", "adobe",
                         "accenture", "infosys", "wipro", "tcs ", "tata consultancy", "hcl ",
                         "myntra", "razorpay", "zomato", "swiggy", "ola ", "paytm", "byju",
                         "atlassian", "linkedin", "twitter", "nvidia", "intel ", "qualcomm",
                         "bosch ", "siemens", "deloitte", "pwc ", "ey ", "kpmg"]
    if any(k in text for k in industry_keywords):
        return "Industry"

    # Government / Research organizations
    govt_keywords = ["isro", "drdo", "dst ", "department of science", "niti aayog", "ministry",
                     "government of india", "govt ", "icar ", "icmr ", "csir ", "dbt ",
                     "atal innovation", "aim ", "startup india", "meity", "nasscom",
                     "national science", "all india", "central government", "state government"]
    if any(k in text for k in govt_keywords):
        return "Government"

    # Community / Open platforms (Devpost, MLH, CTF platforms, etc.)
    community_keywords = ["devpost", "mlh ", "major league hacking", "ctftime", "hackathon.io",
                          "devfolio", "unstop", "codeforces", "hackerearth", "hackerrank",
                          "kaggle", "knowafest", "community", "open source", "github", "gitlab"]
    if any(k in text for k in community_keywords):
        return "Open Platform"

    return "Other"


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

    # Auto-classify organizer category if not already set
    if not event.get("organizer_category"):
        event["organizer_category"] = _classify_organizer(event)

    return event


async def run_all_scrapers():
    print(f"[Scraper] Starting scrape run at {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC")

    # ── Load existing source_ids and titles into memory once ─────────────
    # This prevents N DB queries per event (one big query instead)
    print("[Scraper] Loading existing event index from DB...")
    existing_docs = await events_col.find(
        {}, {"source_id": 1, "title": 1, "_id": 0}
    ).to_list(100000)

    existing_source_ids = {
        d["source_id"].strip().lower()
        for d in existing_docs if d.get("source_id")
    }
    existing_titles = {
        d["title"].strip().lower()
        for d in existing_docs if d.get("title")
    }
    print(f"[Scraper] Index loaded — {len(existing_source_ids)} source_ids, {len(existing_titles)} titles")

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

                    sid = event.get("source_id", "").strip().lower()
                    title = event.get("title", "").strip().lower()

                    # ── Duplicate by source_id ────────────────────────
                    if sid and sid in existing_source_ids:
                        # Update deadline fields only (no re-insert)
                        await events_col.update_one(
                            {"source_id": event["source_id"]},
                            {"$set": {
                                "registration_deadline": event.get("registration_deadline", ""),
                                "event_date": event.get("event_date", ""),
                                "deadline_passed": event.get("deadline_passed", False),
                                "is_active": event.get("is_active", True),
                                "organizer_category": event.get("organizer_category", "Other"),
                                "scraped_at": datetime.utcnow().isoformat()
                            }}
                        )
                        updated_count += 1
                        continue

                    # ── Duplicate by title ────────────────────────────
                    if title and title in existing_titles:
                        skipped_count += 1
                        continue

                    # ── New event — insert ────────────────────────────
                    result = await events_col.insert_one(event)
                    new_count += 1

                    # Add to in-memory index so same-run dupes are caught
                    if sid:
                        existing_source_ids.add(sid)
                    if title:
                        existing_titles.add(title)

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
