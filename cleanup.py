import asyncio
from database import events_col

async def cleanup():
    r1 = await events_col.delete_many({"source": "Static"})
    r2 = await events_col.delete_many({"source_id": {"$regex": "^static_"}})
    r3 = await events_col.delete_many({"registration_link": {"$regex": "example\\.com"}})
    total = r1.deleted_count + r2.deleted_count + r3.deleted_count
    remaining = await events_col.count_documents({})
    print(f"Deleted {total} dummy events. Remaining: {remaining} real events")

asyncio.run(cleanup())
