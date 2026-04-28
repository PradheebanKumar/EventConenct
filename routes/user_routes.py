from fastapi import APIRouter, HTTPException, Depends
from models import AddProjectRequest, UpdateProfileRequest, NotificationPrefsRequest
from database import users_col, events_col, notifications_col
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


@router.get("/dashboard")
async def get_dashboard(current_user=Depends(get_current_user)):
    """All stats needed by the dashboard in one call."""
    email = current_user["email"]
    saved_ids = current_user.get("saved_events", [])
    projects = current_user.get("projects", [])

    # Unread notifications
    unread = await notifications_col.count_documents({"user_email": email, "read": False})

    # Upcoming deadlines from saved events
    upcoming = []
    today = datetime.utcnow().strftime("%Y-%m-%d")
    for sid in saved_ids[:50]:
        try:
            event = await events_col.find_one({"_id": ObjectId(sid), "is_active": True})
            if event and event.get("registration_deadline", "") >= today:
                event["_id"] = str(event["_id"])
                upcoming.append(event)
        except Exception:
            continue
    upcoming.sort(key=lambda x: x.get("registration_deadline", ""))

    # Top recommendations for first project
    top_recs = []
    if projects:
        try:
            from recommender import get_recommendations
            top_recs = await get_recommendations(
                projects[0]["title"],
                projects[0].get("interests", [])
            )
            top_recs = top_recs[:3]
        except Exception:
            pass

    return {
        "saved_count": len(saved_ids),
        "projects_count": len(projects),
        "unread_notifications": unread,
        "upcoming_deadlines": upcoming[:5],
        "top_recommendations": top_recs,
        "name": current_user.get("name", ""),
        "email": email
    }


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


@router.put("/projects/{project_id}")
async def update_project(project_id: str, data: AddProjectRequest, current_user=Depends(get_current_user)):
    await users_col.update_one(
        {"email": current_user["email"], "projects.id": project_id},
        {"$set": {
            "projects.$.title": data.title,
            "projects.$.interests": data.interests
        }}
    )
    return {"message": "Project updated"}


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
        raise HTTPException(status_code=400, detail="Already saved")
    await users_col.update_one(
        {"email": current_user["email"]},
        {"$push": {"saved_events": event_id}}
    )
    await events_col.update_one({"_id": ObjectId(event_id)}, {"$inc": {"save_count": 1}})
    return {"message": "Event saved"}


@router.delete("/save-event/{event_id}")
async def unsave_event(event_id: str, current_user=Depends(get_current_user)):
    await users_col.update_one(
        {"email": current_user["email"]},
        {"$pull": {"saved_events": event_id}}
    )
    await events_col.update_one({"_id": ObjectId(event_id)}, {"$inc": {"save_count": -1}})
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
    today = datetime.utcnow().strftime("%Y-%m-%d")
    for e in events:
        e["_id"] = str(e["_id"])
        # Add deadline status label
        dl = e.get("registration_deadline", "")
        if not dl:
            e["deadline_status"] = "No deadline"
        elif dl < today:
            e["deadline_status"] = "Deadline passed"
        else:
            from datetime import timedelta
            days_left = (datetime.strptime(dl, "%Y-%m-%d") - datetime.utcnow()).days
            if days_left <= 1:
                e["deadline_status"] = "Last day!"
            elif days_left <= 3:
                e["deadline_status"] = f"{days_left} days left"
            elif days_left <= 7:
                e["deadline_status"] = f"{days_left} days left"
            else:
                e["deadline_status"] = f"Closes {dl}"
        result.append(e)

    # Sort: active first, then by deadline
    result.sort(key=lambda x: (x.get("deadline_passed", False), x.get("registration_deadline", "")))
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
