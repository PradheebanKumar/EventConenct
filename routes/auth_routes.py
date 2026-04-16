from fastapi import APIRouter, HTTPException
from models import UserRegister, UserLogin
from database import users_col
from auth import hash_password, verify_password, create_token
from datetime import datetime

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/register")
async def register(data: UserRegister):
    existing = await users_col.find_one({"email": data.email})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    user = {
        "name": data.name,
        "email": data.email,
        "password": hash_password(data.password),
        "college": data.college,
        "department": data.department,
        "projects": [],
        "saved_events": [],
        "notification_prefs": {
            "new_matches": True,
            "deadline_7days": True,
            "deadline_3days": True,
            "deadline_1day": True,
            "weekly_digest": True
        },
        "created_at": datetime.utcnow().isoformat()
    }

    await users_col.insert_one(user)
    token = create_token(data.email)

    return {
        "message": "Registered successfully",
        "token": token,
        "user": {
            "name": data.name,
            "email": data.email,
            "college": data.college,
            "department": data.department
        }
    }


@router.post("/login")
async def login(data: UserLogin):
    user = await users_col.find_one({"email": data.email})
    if not user or not verify_password(data.password, user["password"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    token = create_token(data.email)

    return {
        "message": "Login successful",
        "token": token,
        "user": {
            "name": user["name"],
            "email": user["email"],
            "college": user["college"],
            "department": user["department"]
        }
    }
