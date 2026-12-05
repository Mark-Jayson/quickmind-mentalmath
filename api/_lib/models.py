from typing import Any, List, Literal, Optional

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator

Category = Literal["2x1", "3x1", "2x2", "squaring", "multiples_11", "day_of_week"]
SetSize = Literal[10, 20, 40]


class SignupRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    username: str = Field(min_length=3, max_length=30, pattern=r"^[A-Za-z0-9_.]+$")
    display_name: Optional[str] = Field(default=None, max_length=60)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        return v.strip().lower()

    @field_validator("username")
    @classmethod
    def normalize_username(cls, v: str) -> str:
        return v.strip()

    @field_validator("display_name")
    @classmethod
    def strip_display_name(cls, v: Optional[str]) -> Optional[str]:
        v = (v or "").strip()
        return v or None


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        return v.strip().lower()


class GoogleLoginRequest(BaseModel):
    credential: str = Field(min_length=10)


class ProfileUpdate(BaseModel):
    display_name: Optional[str] = Field(default=None, max_length=60)
    avatar_url: Optional[str] = Field(default=None, max_length=500)

    @field_validator("display_name")
    @classmethod
    def strip_display_name(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        v = v.strip()
        if not v:
            raise ValueError("Display name cannot be empty")
        return v


class SessionSubmit(BaseModel):
    category: Category
    set_size: SetSize
    score: int = Field(ge=0)
    accuracy: float = Field(ge=0.0, le=1.0)
    total_time_ms: int = Field(ge=0)
    avg_time_ms: int = Field(ge=0)
    detail: Optional[List[Any]] = None

    @model_validator(mode="after")
    def score_within_set(self):
        if self.score > self.set_size:
            raise ValueError("score cannot exceed set_size")
        return self


class LessonComplete(BaseModel):
    lesson_id: str = Field(min_length=1, max_length=100)
    quiz_score: Optional[int] = Field(default=None, ge=0)
