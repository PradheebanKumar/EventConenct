"""
Removes duplicate events already in MongoDB.
Dedup strategy (in order of priority):
  1. Same source_id → keep the oldest, delete the rest
  2. Same title (case-insensitive) → keep the one with more data, delete rest

Run:  python dedup.py
"""
import asyncio
import sys, os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database import events_col
from collections import defaultdict


async def dedup():
    print("[Dedup] Loading all events from MongoDB...")
    all_events = await events_col.find({}).to_list(100000)
    print(f"[Dedup] Total events before cleanup: {len(all_events)}")

    to_delete = set()  # _id strings to delete

    # ── Pass 1: Deduplicate by source_id ────────────────────────────────
    source_id_groups = defaultdict(list)
    for e in all_events:
        sid = e.get("source_id", "").strip()
        if sid:
            source_id_groups[sid].append(e)

    for sid, group in source_id_groups.items():
        if len(group) > 1:
            # Keep the one with the most fields filled / earliest _id
            group.sort(key=lambda e: str(e["_id"]))  # oldest first
            keeper = group[0]
            dupes = group[1:]
            for d in dupes:
                to_delete.add(str(d["_id"]))
            print(f"  [source_id] '{sid[:60]}' — kept 1, removing {len(dupes)}")

    # ── Pass 2: Deduplicate by title (case-insensitive) ─────────────────
    # Rebuild from events NOT already marked for deletion
    remaining = [e for e in all_events if str(e["_id"]) not in to_delete]

    title_groups = defaultdict(list)
    for e in remaining:
        title = e.get("title", "").strip().lower()
        if title:
            title_groups[title].append(e)

    for title, group in title_groups.items():
        if len(group) > 1:
            # Score each event: more non-empty fields = better
            def score(e):
                important = ["registration_deadline", "event_date", "description",
                             "registration_link", "organizer", "city", "tags"]
                s = sum(1 for f in important if e.get(f) and e[f] not in ["", [], None])
                # Prefer the one with a real deadline
                if e.get("registration_deadline"):
                    s += 5
                return s

            group.sort(key=score, reverse=True)  # best first
            keeper = group[0]
            dupes = group[1:]
            for d in dupes:
                to_delete.add(str(d["_id"]))
            short_title = title[:50]
            print(f"  [title]     '{short_title}' — kept 1, removing {len(dupes)}")

    # ── Delete all marked duplicates ─────────────────────────────────────
    if not to_delete:
        print("\n[Dedup] No duplicates found! DB is clean.")
        return

    print(f"\n[Dedup] Deleting {len(to_delete)} duplicate events...")
    from bson import ObjectId
    result = await events_col.delete_many(
        {"_id": {"$in": [ObjectId(id_) for id_ in to_delete]}}
    )
    print(f"[Dedup] Deleted: {result.deleted_count}")

    remaining_count = await events_col.count_documents({})
    print(f"[Dedup] Events remaining in DB: {remaining_count}")
    print("[Dedup] Done ✓")


asyncio.run(dedup())
