"""
Run once to add organizer_category to all existing events in MongoDB.
Usage: python backfill_categories.py
"""
import asyncio
import sys, os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database import events_col
from scrapers.scraper_manager import _classify_organizer


async def backfill():
    print("[Backfill] Fetching all events without organizer_category...")
    events = await events_col.find(
        {"organizer_category": {"$exists": False}}
    ).to_list(10000)

    print(f"[Backfill] Found {len(events)} events to update")
    updated = 0

    for event in events:
        category = _classify_organizer(event)
        await events_col.update_one(
            {"_id": event["_id"]},
            {"$set": {"organizer_category": category}}
        )
        updated += 1

    print(f"[Backfill] Done — updated {updated} events")

    # Print breakdown
    from collections import Counter
    pipeline = [
        {"$group": {"_id": "$organizer_category", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}}
    ]
    result = await events_col.aggregate(pipeline).to_list(20)
    print("\n[Backfill] Category breakdown:")
    for r in result:
        print(f"  {r['_id'] or 'Other':20s} → {r['count']} events")


asyncio.run(backfill())
