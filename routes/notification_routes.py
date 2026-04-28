from fastapi import APIRouter, Depends, HTTPException
from database import notifications_col
from auth import get_current_user
from bson import ObjectId

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("")
async def get_notifications(current_user=Depends(get_current_user)):
    notifications = await notifications_col.find(
        {"user_email": current_user["email"]}
    ).sort("created_at", -1).limit(50).to_list(50)

    result = []
    for n in notifications:
        n["_id"] = str(n["_id"])
        result.append(n)

    unread_count = await notifications_col.count_documents(
        {"user_email": current_user["email"], "read": False}
    )

    return {"notifications": result, "unread_count": unread_count}


@router.put("/read-all")
async def mark_all_read(current_user=Depends(get_current_user)):
    await notifications_col.update_many(
        {"user_email": current_user["email"], "read": False},
        {"$set": {"read": True}}
    )
    return {"message": "All notifications marked as read"}


@router.put("/{notif_id}/read")
async def mark_read(notif_id: str, current_user=Depends(get_current_user)):
    try:
        await notifications_col.update_one(
            {"_id": ObjectId(notif_id), "user_email": current_user["email"]},
            {"$set": {"read": True}}
        )
        return {"message": "Marked as read"}
    except Exception:
        raise HTTPException(status_code=404, detail="Notification not found")


@router.delete("")
async def clear_all_notifications(current_user=Depends(get_current_user)):
    result = await notifications_col.delete_many({"user_email": current_user["email"]})
    return {"message": f"Cleared {result.deleted_count} notifications"}


@router.delete("/{notif_id}")
async def delete_notification(notif_id: str, current_user=Depends(get_current_user)):
    try:
        await notifications_col.delete_one(
            {"_id": ObjectId(notif_id), "user_email": current_user["email"]}
        )
        return {"message": "Notification deleted"}
    except Exception:
        raise HTTPException(status_code=404, detail="Notification not found")
