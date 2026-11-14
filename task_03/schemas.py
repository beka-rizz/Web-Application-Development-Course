import re
from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class AttendanceStatus(str, Enum):
    PRESENT = "PRESENT"
    ABSENT = "ABSENT"
    LATE = "LATE"


def _strip(value):
    if isinstance(value, str):
        return value.strip()
    return value


class CourseWrite(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    code: str = Field(min_length=2, max_length=20)
    description: str | None = Field(default=None, max_length=500)

    @field_validator("name", "code", "description", mode="before")
    @classmethod
    def strip_text(cls, value):
        return _strip(value)

    @field_validator("code")
    @classmethod
    def check_code(cls, value):
        if not re.fullmatch(r"[A-Za-z0-9-]+", value):
            raise ValueError("Code may contain only letters, numbers, and hyphens")
        return value


class StudentWrite(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    first_name: str = Field(alias="firstName", min_length=1, max_length=50)
    last_name: str = Field(alias="lastName", min_length=1, max_length=50)
    email: str = Field(max_length=120)
    student_number: str = Field(alias="studentNumber", min_length=1, max_length=20)

    @field_validator("first_name", "last_name", "email", "student_number", mode="before")
    @classmethod
    def strip_text(cls, value):
        return _strip(value)

    @field_validator("email")
    @classmethod
    def check_email(cls, value):
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value):
            raise ValueError("Invalid email")
        return value


class StudentUpdate(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    first_name: str | None = Field(default=None, alias="firstName", min_length=1, max_length=50)
    last_name: str | None = Field(default=None, alias="lastName", min_length=1, max_length=50)
    email: str | None = Field(default=None, max_length=120)
    student_number: str | None = Field(default=None, alias="studentNumber", min_length=1, max_length=20)

    @field_validator("first_name", "last_name", "email", "student_number", mode="before")
    @classmethod
    def strip_text(cls, value):
        return _strip(value)

    @field_validator("email")
    @classmethod
    def check_email(cls, value):
        if value is None:
            return value
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value):
            raise ValueError("Invalid email")
        return value

    @model_validator(mode="after")
    def at_least_one(self):
        if not self.model_fields_set:
            raise ValueError("At least one field is required")
        return self


class SessionWrite(BaseModel):
    topic: str = Field(min_length=1, max_length=200)
    date: datetime

    @field_validator("topic", mode="before")
    @classmethod
    def strip_text(cls, value):
        return _strip(value)


class AttendanceWrite(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    student_id: int = Field(alias="studentId", gt=0)
    status: AttendanceStatus
    note: str | None = Field(default=None, max_length=300)

    @field_validator("note", mode="before")
    @classmethod
    def strip_text(cls, value):
        return _strip(value)


class AttendanceUpdate(BaseModel):
    status: AttendanceStatus | None = None
    note: str | None = Field(default=None, max_length=300)

    @field_validator("note", mode="before")
    @classmethod
    def strip_text(cls, value):
        return _strip(value)

    @model_validator(mode="after")
    def at_least_one(self):
        if not self.model_fields_set:
            raise ValueError("At least one field is required")
        return self
