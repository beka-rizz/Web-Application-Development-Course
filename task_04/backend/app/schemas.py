import re
from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class ApiModel(BaseModel):
    model_config = ConfigDict(populate_by_name=True)


class AttendanceStatus(str, Enum):
    PRESENT = "PRESENT"
    ABSENT = "ABSENT"
    LATE = "LATE"


def _strip(value):
    if isinstance(value, str):
        return value.strip()
    return value


def _blank_to_none(value):
    value = _strip(value)
    if value == "":
        return None
    return value


class Signup(ApiModel):
    username: str = Field(min_length=3, max_length=30)
    email: str = Field(max_length=120)
    password: str = Field(min_length=8, max_length=72)
    full_name: str | None = Field(default=None, alias="fullName", max_length=80)

    @field_validator("username", mode="before")
    @classmethod
    def clean_username(cls, value):
        if isinstance(value, str):
            return value.strip().lower()
        return value

    @field_validator("username")
    @classmethod
    def check_username(cls, value):
        if not re.fullmatch(r"[a-z0-9_]+", value):
            raise ValueError("Username may contain only letters, numbers, and underscores")
        return value

    @field_validator("email", mode="before")
    @classmethod
    def clean_email(cls, value):
        if isinstance(value, str):
            return value.strip().lower()
        return value

    @field_validator("email")
    @classmethod
    def check_email(cls, value):
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value):
            raise ValueError("Invalid email")
        return value

    @field_validator("full_name", mode="before")
    @classmethod
    def clean_full_name(cls, value):
        return _blank_to_none(value)

    @field_validator("full_name")
    @classmethod
    def check_full_name(cls, value):
        if value is not None and not 1 <= len(value) <= 80:
            raise ValueError("Full name must be 1–80 characters")
        return value

    @field_validator("password")
    @classmethod
    def check_password(cls, value):
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Password must be at most 72 bytes")
        return value


class Login(ApiModel):
    username: str = Field(min_length=1, max_length=30)
    password: str = Field(min_length=1, max_length=72)

    @field_validator("username", mode="before")
    @classmethod
    def clean_username(cls, value):
        if isinstance(value, str):
            return value.strip().lower()
        return value


class UsernameUpdate(ApiModel):
    username: str = Field(min_length=3, max_length=30)

    @field_validator("username", mode="before")
    @classmethod
    def clean_username(cls, value):
        if isinstance(value, str):
            return value.strip().lower()
        return value

    @field_validator("username")
    @classmethod
    def check_username(cls, value):
        if not re.fullmatch(r"[a-z0-9_]+", value):
            raise ValueError("Username may contain only letters, numbers, and underscores")
        return value


class PasswordChange(ApiModel):
    current_password: str = Field(alias="currentPassword", min_length=1, max_length=72)
    new_password: str = Field(alias="newPassword", min_length=8, max_length=72)

    @field_validator("new_password")
    @classmethod
    def check_password(cls, value):
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Password must be at most 72 bytes")
        return value


class ProfileCreate(ApiModel):
    user_id: int = Field(alias="userId", gt=0)
    full_name: str = Field(alias="fullName", min_length=1, max_length=80)
    phone: str | None = Field(default=None, max_length=30)
    bio: str | None = Field(default=None, max_length=300)

    @field_validator("full_name", mode="before")
    @classmethod
    def strip_name(cls, value):
        return _strip(value)

    @field_validator("phone", "bio", mode="before")
    @classmethod
    def blank_optional(cls, value):
        return _blank_to_none(value)


class ProfileReplace(ApiModel):
    full_name: str = Field(alias="fullName", min_length=1, max_length=80)
    phone: str | None = Field(default=None, max_length=30)
    bio: str | None = Field(default=None, max_length=300)

    @field_validator("full_name", mode="before")
    @classmethod
    def strip_name(cls, value):
        return _strip(value)

    @field_validator("phone", "bio", mode="before")
    @classmethod
    def blank_optional(cls, value):
        return _blank_to_none(value)


class ProfileUpdate(ApiModel):
    full_name: str | None = Field(default=None, alias="fullName", min_length=1, max_length=80)
    phone: str | None = Field(default=None, max_length=30)
    bio: str | None = Field(default=None, max_length=300)

    @field_validator("full_name", mode="before")
    @classmethod
    def strip_name(cls, value):
        return _strip(value)

    @field_validator("phone", "bio", mode="before")
    @classmethod
    def blank_optional(cls, value):
        return _blank_to_none(value)

    @model_validator(mode="after")
    def at_least_one(self):
        if not self.model_fields_set:
            raise ValueError("At least one field is required")
        if "full_name" in self.model_fields_set and self.full_name is None:
            raise ValueError("Full name cannot be null")
        return self


class CourseWrite(ApiModel):
    name: str = Field(min_length=1, max_length=120)
    code: str = Field(min_length=2, max_length=20)
    description: str | None = Field(default=None, max_length=500)

    @field_validator("name", mode="before")
    @classmethod
    def strip_name(cls, value):
        return _strip(value)

    @field_validator("description", mode="before")
    @classmethod
    def blank_description(cls, value):
        return _blank_to_none(value)

    @field_validator("code", mode="before")
    @classmethod
    def strip_code(cls, value):
        value = _strip(value)
        if isinstance(value, str):
            return value.upper()
        return value

    @field_validator("code")
    @classmethod
    def check_code(cls, value):
        if not re.fullmatch(r"[A-Z0-9-]+", value):
            raise ValueError("Code may contain only letters, numbers, and hyphens")
        return value


class CourseUpdate(ApiModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    code: str | None = Field(default=None, min_length=2, max_length=20)
    description: str | None = Field(default=None, max_length=500)

    @field_validator("name", mode="before")
    @classmethod
    def strip_name(cls, value):
        return _strip(value)

    @field_validator("description", mode="before")
    @classmethod
    def blank_description(cls, value):
        return _blank_to_none(value)

    @field_validator("code", mode="before")
    @classmethod
    def strip_code(cls, value):
        value = _strip(value)
        if isinstance(value, str):
            return value.upper()
        return value

    @field_validator("code")
    @classmethod
    def check_code(cls, value):
        if value is None:
            return value
        if not re.fullmatch(r"[A-Z0-9-]+", value):
            raise ValueError("Code may contain only letters, numbers, and hyphens")
        return value

    @model_validator(mode="after")
    def at_least_one(self):
        if not self.model_fields_set:
            raise ValueError("At least one field is required")
        if "name" in self.model_fields_set and self.name is None:
            raise ValueError("Name cannot be null")
        if "code" in self.model_fields_set and self.code is None:
            raise ValueError("Code cannot be null")
        return self


class StudentWrite(ApiModel):
    first_name: str = Field(alias="firstName", min_length=1, max_length=50)
    last_name: str = Field(alias="lastName", min_length=1, max_length=50)
    email: str = Field(max_length=120)
    student_number: str = Field(alias="studentNumber", min_length=1, max_length=20)

    @field_validator("first_name", "last_name", mode="before")
    @classmethod
    def strip_text(cls, value):
        return _strip(value)

    @field_validator("email", mode="before")
    @classmethod
    def clean_email(cls, value):
        if isinstance(value, str):
            return value.strip().lower()
        return value

    @field_validator("email")
    @classmethod
    def check_email(cls, value):
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value):
            raise ValueError("Invalid email")
        return value

    @field_validator("student_number", mode="before")
    @classmethod
    def clean_number(cls, value):
        value = _strip(value)
        if isinstance(value, str):
            return value.upper()
        return value


class StudentCreate(StudentWrite):
    course_id: int = Field(alias="courseId", gt=0)


class StudentUpdate(ApiModel):
    first_name: str | None = Field(default=None, alias="firstName", min_length=1, max_length=50)
    last_name: str | None = Field(default=None, alias="lastName", min_length=1, max_length=50)
    email: str | None = Field(default=None, max_length=120)
    student_number: str | None = Field(default=None, alias="studentNumber", min_length=1, max_length=20)
    course_id: int | None = Field(default=None, alias="courseId", gt=0)

    @field_validator("first_name", "last_name", mode="before")
    @classmethod
    def strip_text(cls, value):
        return _strip(value)

    @field_validator("email", mode="before")
    @classmethod
    def clean_email(cls, value):
        if isinstance(value, str):
            return value.strip().lower()
        return value

    @field_validator("email")
    @classmethod
    def check_email(cls, value):
        if value is None:
            return value
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value):
            raise ValueError("Invalid email")
        return value

    @field_validator("student_number", mode="before")
    @classmethod
    def clean_number(cls, value):
        value = _strip(value)
        if isinstance(value, str):
            return value.upper()
        return value

    @model_validator(mode="after")
    def at_least_one(self):
        if not self.model_fields_set:
            raise ValueError("At least one field is required")
        for name in ("first_name", "last_name", "email", "student_number", "course_id"):
            if name in self.model_fields_set and getattr(self, name) is None:
                raise ValueError("This field cannot be null")
        return self


class SessionWrite(ApiModel):
    topic: str = Field(min_length=1, max_length=200)
    date: datetime

    @field_validator("topic", mode="before")
    @classmethod
    def strip_topic(cls, value):
        return _strip(value)

    @field_validator("date", mode="before")
    @classmethod
    def date_only(cls, value):
        if isinstance(value, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", value.strip()):
            return value.strip() + "T00:00:00Z"
        return value


class SessionCreate(SessionWrite):
    course_id: int = Field(alias="courseId", gt=0)


class SessionUpdate(ApiModel):
    topic: str | None = Field(default=None, min_length=1, max_length=200)
    date: datetime | None = None
    course_id: int | None = Field(default=None, alias="courseId", gt=0)

    @field_validator("topic", mode="before")
    @classmethod
    def strip_topic(cls, value):
        return _strip(value)

    @field_validator("date", mode="before")
    @classmethod
    def date_only(cls, value):
        if isinstance(value, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", value.strip()):
            return value.strip() + "T00:00:00Z"
        return value

    @model_validator(mode="after")
    def at_least_one(self):
        if not self.model_fields_set:
            raise ValueError("At least one field is required")
        for name in ("topic", "date", "course_id"):
            if name in self.model_fields_set and getattr(self, name) is None:
                raise ValueError("This field cannot be null")
        return self


class AttendanceCreate(ApiModel):
    student_id: int = Field(alias="studentId", gt=0)
    session_id: int = Field(alias="sessionId", gt=0)
    status: AttendanceStatus
    note: str | None = Field(default=None, max_length=300)

    @field_validator("note", mode="before")
    @classmethod
    def blank_note(cls, value):
        return _blank_to_none(value)


class AttendanceNestedCreate(ApiModel):
    student_id: int = Field(alias="studentId", gt=0)
    status: AttendanceStatus
    note: str | None = Field(default=None, max_length=300)

    @field_validator("note", mode="before")
    @classmethod
    def blank_note(cls, value):
        return _blank_to_none(value)


class AttendanceReplace(ApiModel):
    status: AttendanceStatus
    note: str | None = Field(default=None, max_length=300)

    @field_validator("note", mode="before")
    @classmethod
    def blank_note(cls, value):
        return _blank_to_none(value)


class AttendanceUpdate(ApiModel):
    status: AttendanceStatus | None = None
    note: str | None = Field(default=None, max_length=300)

    @field_validator("note", mode="before")
    @classmethod
    def blank_note(cls, value):
        return _blank_to_none(value)

    @model_validator(mode="after")
    def at_least_one(self):
        if not self.model_fields_set:
            raise ValueError("At least one field is required")
        if "status" in self.model_fields_set and self.status is None:
            raise ValueError("Status cannot be null")
        return self
