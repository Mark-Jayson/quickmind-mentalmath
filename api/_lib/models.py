from typing import List, Literal, Optional, Union
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator

from .names import problem_with

USERNAME_PATTERN = r"^[A-Za-z0-9_.]+$"


def _check_name(v: Optional[str]) -> Optional[str]:
    if v:
        reason = problem_with(v)
        if reason:
            raise ValueError(reason)
    return v

Category = Literal["2x1", "3x1", "2x2", "squaring", "multiples_11", "day_of_week"]
SetSize = Literal[10, 20, 40]


def _norm_email(v: str) -> str:
    return v.strip().lower()


def _clean_display_name(v: Optional[str]) -> Optional[str]:
    v = " ".join((v or "").split())
    return _check_name(v) or None


Password = Field(min_length=8, max_length=128)
Username = Field(min_length=3, max_length=30, pattern=USERNAME_PATTERN)


class SignupRequest(BaseModel):
    email: EmailStr
    password: str = Password
    username: str = Username
    display_name: Optional[str] = Field(default=None, max_length=60)
    # Neutral age question. Under-13s need a parent to create the account.
    birth_year: Optional[int] = Field(default=None, ge=1900, le=2100)
    parent_consent: bool = False

    _email = field_validator("email")(classmethod(lambda cls, v: _norm_email(v)))
    _display = field_validator("display_name")(classmethod(lambda cls, v: _clean_display_name(v)))

    @field_validator("username")
    @classmethod
    def check_username(cls, v: str) -> str:
        return _check_name(v.strip())


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

    _email = field_validator("email")(classmethod(lambda cls, v: _norm_email(v)))


class GoogleLoginRequest(BaseModel):
    credential: str = Field(min_length=10)


class ProfileUpdate(BaseModel):
    display_name: Optional[str] = Field(default=None, max_length=60)
    username: Optional[str] = Field(default=None, min_length=3, max_length=30, pattern=USERNAME_PATTERN)
    leaderboard_visible: Optional[bool] = None

    @field_validator("display_name")
    @classmethod
    def check_display_name(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        v = _clean_display_name(v)
        if not v:
            raise ValueError("Display name cannot be empty")
        return v

    @field_validator("username")
    @classmethod
    def check_username(cls, v: Optional[str]) -> Optional[str]:
        return None if v is None else _check_name(v.strip())


class ForgotPasswordRequest(BaseModel):
    email: EmailStr

    _email = field_validator("email")(classmethod(lambda cls, v: _norm_email(v)))


class ResetPasswordRequest(BaseModel):
    token: str = Field(min_length=20, max_length=200)
    password: str = Password


class VerifyEmailRequest(BaseModel):
    token: str = Field(min_length=20, max_length=200)


class ChangePasswordRequest(BaseModel):
    current_password: Optional[str] = Field(default=None, max_length=128)  # not needed for Google-only accounts
    new_password: str = Password


class DeleteAccountRequest(BaseModel):
    # Password for email accounts; Google-only accounts type their username instead.
    password: Optional[str] = Field(default=None, max_length=128)
    confirm_username: Optional[str] = Field(default=None, max_length=30)


class GameStart(BaseModel):
    category: Category
    set_size: SetSize


class GameSubmit(BaseModel):
    game_id: UUID
    # One entry per question, in order: the player's answer (a number, or a
    # weekday name for the calendar category) and how long it took.
    answers: List[Optional[Union[int, str]]] = Field(max_length=40)
    times_ms: List[int] = Field(max_length=40)

    @field_validator("answers")
    @classmethod
    def short_answers(cls, v):
        for a in v:
            if isinstance(a, str) and len(a) > 20:
                raise ValueError("Answer too long")
        return v

    @field_validator("times_ms")
    @classmethod
    def sane_times(cls, v):
        # Clamp to [0, 1 hour] per question.
        return [min(max(int(t), 0), 3_600_000) for t in v]

    @model_validator(mode="after")
    def same_length(self):
        if len(self.answers) != len(self.times_ms):
            raise ValueError("answers and times_ms must be the same length")
        return self


class LessonComplete(BaseModel):
    lesson_id: str = Field(min_length=1, max_length=100)
    quiz_score: Optional[int] = Field(default=None, ge=0)
