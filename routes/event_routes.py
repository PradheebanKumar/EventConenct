from fastapi import APIRouter, Query, HTTPException, Depends
from models import RecommendRequest, ExplainRequest
from database import events_col, users_col
from recommender import get_recommendations, explain_match, semantic_search
from auth import get_current_user
from bson import ObjectId
from datetime import datetime

router = APIRouter(prefix="/events", tags=["Events"])


def _serialize(event: dict) -> dict:
    event["_id"] = str(event["_id"])
    return event


@router.get("")
async def get_events(
    type: str = Query(None),
    mode: str = Query(None),
    tag: str = Query(None),
    search: str = Query(None),
    source: str = Query(None),
    org_category: str = Query(None),
    skip: int = Query(0),
    limit: int = Query(20)
):
    query = {"is_active": True}

    if type and type.lower() != "all":
        query["type"] = {"$regex": type, "$options": "i"}

    if mode and mode.lower() != "all":
        query["mode"] = {"$regex": mode, "$options": "i"}

    if tag:
        query["tags"] = {"$elemMatch": {"$regex": tag, "$options": "i"}}

    if source and source.lower() != "all":
        query["source"] = {"$regex": source, "$options": "i"}

    if org_category and org_category.lower() != "all":
        query["organizer_category"] = {"$regex": org_category, "$options": "i"}

    if search:
        query["$or"] = [
            {"title": {"$regex": search, "$options": "i"}},
            {"description": {"$regex": search, "$options": "i"}},
            {"tags": {"$elemMatch": {"$regex": search, "$options": "i"}}},
            {"organizer": {"$regex": search, "$options": "i"}},
            {"organizer_category": {"$regex": search, "$options": "i"}}
        ]

    total = await events_col.count_documents(query)
    events = await events_col.find(query).sort("scraped_at", -1).skip(skip).limit(limit).to_list(limit)

    return {
        "events": [_serialize(e) for e in events],
        "total": total,
        "skip": skip,
        "limit": limit,
        "has_more": (skip + limit) < total
    }


@router.get("/stats")
async def get_stats():
    """Platform-wide statistics for dashboard."""
    total = await events_col.count_documents({"is_active": True})
    hackathons = await events_col.count_documents({"is_active": True, "type": {"$regex": "hackathon", "$options": "i"}})
    competitions = await events_col.count_documents({"is_active": True, "type": {"$regex": "competition", "$options": "i"}})
    workshops = await events_col.count_documents({"is_active": True, "type": {"$regex": "workshop", "$options": "i"}})
    online = await events_col.count_documents({"is_active": True, "mode": "online"})
    total_users = await users_col.count_documents({})

    # Sources breakdown
    pipeline = [
        {"$match": {"is_active": True}},
        {"$group": {"_id": "$source", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}}
    ]
    sources = await events_col.aggregate(pipeline).to_list(20)

    # Organizer category breakdown
    org_pipeline = [
        {"$match": {"is_active": True}},
        {"$group": {"_id": "$organizer_category", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}}
    ]
    org_categories = await events_col.aggregate(org_pipeline).to_list(20)

    return {
        "total_events": total,
        "hackathons": hackathons,
        "competitions": competitions,
        "workshops": workshops,
        "online_events": online,
        "total_users": total_users,
        "sources": [{"source": s["_id"], "count": s["count"]} for s in sources],
        "org_categories": [{"category": c["_id"] or "Other", "count": c["count"]} for c in org_categories]
    }


@router.get("/trending")
async def get_trending(limit: int = Query(10)):
    """Events with the most saves."""
    events = await events_col.find(
        {"is_active": True}
    ).sort("save_count", -1).limit(limit).to_list(limit)
    return {"trending": [_serialize(e) for e in events]}


@router.get("/deadline-soon")
async def get_deadline_soon(days: int = Query(7)):
    """Events with deadlines in the next N days."""
    today = datetime.utcnow()
    from_date = today.strftime("%Y-%m-%d")
    to_date = (today.replace(hour=23, minute=59) + __import__("datetime").timedelta(days=days)).strftime("%Y-%m-%d")

    events = await events_col.find({
        "is_active": True,
        "deadline_passed": False,
        "registration_deadline": {"$gte": from_date, "$lte": to_date}
    }).sort("registration_deadline", 1).to_list(50)

    return {"events": [_serialize(e) for e in events], "total": len(events)}


@router.post("/recommend")
async def recommend(data: RecommendRequest):
    recs = await get_recommendations(data.project_title, data.interests or [])
    return {
        "project_title": data.project_title,
        "recommendations": recs,
        "total": len(recs)
    }


@router.get("/search")
async def search_events(
    q: str = Query(...),
    limit: int = Query(20),
    type: str = Query(None),
    mode: str = Query(None),
    org_category: str = Query(None),
):
    """BERT semantic search — understands meaning, not just letters."""
    filters = {}
    if type and type.lower() != "all":
        filters["type"] = type
    if mode and mode.lower() != "all":
        filters["mode"] = mode
    if org_category and org_category.lower() != "all":
        filters["org_category"] = org_category

    results = await semantic_search(q, filters=filters, top_k=limit)
    return {"results": results, "total": len(results), "query": q}


@router.get("/{event_id}")
async def get_event(event_id: str):
    try:
        event = await events_col.find_one({"_id": ObjectId(event_id)})
        if not event:
            raise HTTPException(status_code=404, detail="Event not found")
        return _serialize(event)
    except Exception:
        raise HTTPException(status_code=404, detail="Event not found")


@router.post("/{event_id}/explain")
async def get_explanation(event_id: str, data: ExplainRequest):
    try:
        event = await events_col.find_one({"_id": ObjectId(event_id)})
        if not event:
            raise HTTPException(status_code=404, detail="Event not found")
        event = _serialize(event)
        explanation = await explain_match(data.project_title, event)
        return {"explanation": explanation}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{event_id}/save")
async def save_event_route(event_id: str, current_user=Depends(get_current_user)):
    """Save event and increment save_count."""
    if event_id in current_user.get("saved_events", []):
        raise HTTPException(status_code=400, detail="Already saved")
    await users_col.update_one(
        {"email": current_user["email"]},
        {"$push": {"saved_events": event_id}}
    )
    await events_col.update_one(
        {"_id": ObjectId(event_id)},
        {"$inc": {"save_count": 1}}
    )
    return {"message": "Event saved"}


@router.delete("/{event_id}/save")
async def unsave_event_route(event_id: str, current_user=Depends(get_current_user)):
    """Unsave event and decrement save_count."""
    await users_col.update_one(
        {"email": current_user["email"]},
        {"$pull": {"saved_events": event_id}}
    )
    await events_col.update_one(
        {"_id": ObjectId(event_id)},
        {"$inc": {"save_count": -1}}
    )
    return {"message": "Event unsaved"}
