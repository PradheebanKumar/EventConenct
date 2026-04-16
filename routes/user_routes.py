from fastapi import APIRouter, HTTPException, Depends
from models import AddProjectRequest, UpdateProfileRequest, NotificationPrefsRequest
from database import users_col, events_col
from auth import get_current_user
from datetime import datetime
from bson import ObjectId
import uuid

router = APIRouter(prefix="/user", tags=["User"])


@router.get("/profile")
async def get_profile(current_user=Depends(get_current_user)):
    user = dict(current_user)
    user.pop("_id", None)
    user.pop("password", None)
    return user


@router.put("/profile")
async def update_profile(data: UpdateProfileRequest, current_user=Depends(get_current_user)):
    updates = {k: v for k, v in data.dict().items() if v is not None}
    if updates:
        await users_col.update_one({"email": current_user["email"]}, {"$set": updates})
    return {"message": "Profile updated"}


@router.post("/projects")
async def add_project(data: AddProjectRequest, current_user=Depends(get_current_user)):
    project = {
        "id": str(uuid.uuid4()),
        "title": data.title,
        "interests": data.interests,
        "added_on": datetime.utcnow().strftime("%Y-%m-%d")
    }
    await users_col.update_one(
        {"email": current_user["email"]},
        {"$push": {"projects": project}}
    )
    return {"message": "Project added", "project": project}


@router.delete("/projects/{project_id}")
async def delete_project(project_id: str, current_user=Depends(get_current_user)):
    await users_col.update_one(
        {"email": current_user["email"]},
        {"$pull": {"projects": {"id": project_id}}}
    )
    return {"message": "Project removed"}


@router.post("/save-event/{event_id}")
async def save_event(event_id: str, current_user=Depends(get_current_user)):
    if event_id in current_user.get("saved_events", []):
        raise HTTPException(status_code=400, detail="Event already saved")
    await users_col.update_one(
        {"email": current_user["email"]},
        {"$push": {"saved_events": event_id}}
    )
    return {"message": "Event saved"}


@router.delete("/save-event/{event_id}")
async def unsave_event(event_id: str, current_user=Depends(get_current_user)):
    await users_col.update_one(
        {"email": current_user["email"]},
        {"$pull": {"saved_events": event_id}}
    )
    return {"message": "Event removed from saved"}


@router.get("/saved-events")
async def get_saved_events(current_user=Depends(get_current_user)):
    saved_ids = current_user.get("saved_events", [])
    if not saved_ids:
        return {"saved_events": [], "total": 0}

    object_ids = []
    for sid in saved_ids:
        try:
            object_ids.append(ObjectId(sid))
        except Exception:
            pass

    events = await events_col.find({"_id": {"$in": object_ids}}).to_list(200)
    result = []
    for e in events:
        e["_id"] = str(e["_id"])
        result.append(e)
    return {"saved_events": result, "total": len(result)}


@router.put("/notification-prefs")
async def update_notification_prefs(data: NotificationPrefsRequest, current_user=Depends(get_current_user)):
    updates = {}
    for key, val in data.dict().items():
        if val is not None:
            updates[f"notification_prefs.{key}"] = val
    if updates:
        await users_col.update_one({"email": current_user["email"]}, {"$set": updates})
    return {"message": "Notification preferences updated"}
