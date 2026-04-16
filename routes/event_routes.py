from fastapi import APIRouter, Query, HTTPException
from models import RecommendRequest, ExplainRequest
from database import events_col
from recommender import get_recommendations, explain_match
from bson import ObjectId

router = APIRouter(prefix="/events", tags=["Events"])


@router.get("")
async def get_events(type: str = Query(None), limit: int = Query(100)):
    query = {"is_active": True}
    if type and type.lower() != "all":
        query["type"] = {"$regex": type, "$options": "i"}

    events = await events_col.find(query).limit(limit).to_list(limit)
    result = []
    for e in events:
        e["_id"] = str(e["_id"])
        result.append(e)
    return {"events": result, "total": len(result)}


@router.post("/recommend")
async def recommend(data: RecommendRequest):
    recs = await get_recommendations(data.project_title, data.interests or [])
    return {
        "project_title": data.project_title,
        "recommendations": recs,
        "total": len(recs)
    }


@router.get("/{event_id}")
async def get_event(event_id: str):
    try:
        event = await events_col.find_one({"_id": ObjectId(event_id)})
        if not event:
            raise HTTPException(status_code=404, detail="Event not found")
        event["_id"] = str(event["_id"])
        return event
    except Exception:
        raise HTTPException(status_code=404, detail="Event not found")


@router.post("/{event_id}/explain")
async def get_explanation(event_id: str, data: ExplainRequest):
    try:
        event = await events_col.find_one({"_id": ObjectId(event_id)})
        if not event:
            raise HTTPException(status_code=404, detail="Event not found")
        event["_id"] = str(event["_id"])
        explanation = await explain_match(data.project_title, event)
        return {"explanation": explanation}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
