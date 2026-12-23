from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class LoginIn(BaseModel):
    username: str
    password: str


class ProfileIn(BaseModel):
    nickname: str = Field(min_length=1, max_length=50)


class PasswordIn(BaseModel):
    old_password: str
    new_password: str = Field(min_length=6, max_length=100)


class ResetPasswordIn(BaseModel):
    user_id: int
    new_password: str = Field(min_length=6, max_length=100)


class RecordIn(BaseModel):
    content: str = Field(min_length=1, max_length=5000)
    points: int = Field(ge=1, le=999)
    happened_at: Optional[datetime] = None
    location_name: Optional[str] = Field(default=None, max_length=255)
    tag: Optional[str] = Field(default=None, max_length=50)
    member_ids: List[int] = []
    photo_ids: List[int] = []


class CommentIn(BaseModel):
    content: str = Field(min_length=1, max_length=1000)


class ReactionIn(BaseModel):
    emoji: str = Field(min_length=1, max_length=16)


class ScoreIn(BaseModel):
    points: int = Field(ge=1, le=999)


class FixIn(BaseModel):
    user_id: int
    points: int = Field(ge=-999, le=999)
    reason: Optional[str] = Field(default=None, max_length=255)


class AnniversaryIn(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    month: int = Field(ge=1, le=12)
    day: int = Field(ge=1, le=31)
    year: Optional[int] = Field(default=None, ge=1900, le=2100)


class BirthdayIn(BaseModel):
    month: Optional[int] = Field(default=None, ge=1, le=12)
    day: Optional[int] = Field(default=None, ge=1, le=31)


class SettingIn(BaseModel):
    value: str = Field(min_length=1, max_length=255)
