from pydantic import BaseModel, EmailStr
from typing import Optional, List


class UserRegister(BaseModel):
    name: str
    email: EmailStr
    password: str
    college: str
    department: str


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class AddProjectRequest(BaseModel):
    title: str
    interests: List[str] = []


class UpdateProfileRequest(BaseModel):
    name: Optional[str] = None
    college: Optional[str] = None
    department: Optional[str] = None


class NotificationPrefsRequest(BaseModel):
    new_matches: Optional[bool] = None
    deadline_7days: Optional[bool] = None
    deadline_3days: Optional[bool] = None
    deadline_1day: Optional[bool] = None
    weekly_digest: Optional[bool] = None


class RecommendRequest(BaseModel):
    project_title: str
    interests: Optional[List[str]] = []


class ExplainRequest(BaseModel):
    project_title: str
