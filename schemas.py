from pydantic import BaseModel, EmailStr
from typing import List, Optional

class UserCreate(BaseModel):
    name: str
    email: EmailStr
    password: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class GoogleLogin(BaseModel):
    credential: str

class PasswordReset(BaseModel):
    email: EmailStr
    new_password: str

class UserResponse(BaseModel):
    id: int
    name: str
    email: EmailStr

    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str
    user: UserResponse

class SubtaskCreate(BaseModel):
    title: str
    is_done: Optional[bool] = False

class SubtaskUpdate(BaseModel):
    is_done: bool

class SubtaskResponse(SubtaskCreate):
    id: int
    task_id: int

    class Config:
        from_attributes = True

class ReminderResponse(BaseModel):
    id: int
    remind_at: str

    class Config:
        from_attributes = True

class TaskCreate(BaseModel):
    title: str
    date: str
    time: Optional[str] = "09:00"
    priority: Optional[str] = "media"
    status: Optional[str] = "todo"
    category: Optional[str] = "estudos"
    location_name: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    subtasks: Optional[List[SubtaskCreate]] = []
    reminders: Optional[List[str]] = []

class TaskStatusUpdate(BaseModel):
    status: str

class TaskResponse(BaseModel):
    id: int
    user_id: int
    title: str
    date: str
    time: str
    priority: str
    status: str
    category: str
    location_name: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    subtasks: List[SubtaskResponse] = []
    reminders: List[ReminderResponse] = []

    class Config:
        from_attributes = True