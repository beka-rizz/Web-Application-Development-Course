import json

from fastapi import Request

from app.errors import ApiError
from app.validate import (
    parse_email,
    parse_optional_id,
    parse_password,
    parse_text,
    parse_visibility,
)


async def read_json(request: Request):
    raw = await request.body()
    if not raw:
        return {}
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as error:
        raise ApiError(400, "Request body must be valid JSON.") from error
    if not isinstance(data, dict):
        raise ApiError(400, "Request body must be a JSON object.")
    return data


def parse_signup(body):
    return {
        "email": parse_email(body.get("email")),
        "password": parse_password(body.get("password")),
        "display_name": parse_text(body.get("display_name"), "display_name", 60, required=True),
    }


def parse_login(body):
    email_value = body.get("email")
    password = body.get("password")
    if not isinstance(email_value, str) or not isinstance(password, str):
        raise ApiError(400, "Enter your email and password.")
    if not email_value.strip() or not password:
        raise ApiError(400, "Enter your email and password.")
    if len(password) > 72 or len(password.encode("utf-8")) > 72:
        raise ApiError(400, "Password must be 8 to 72 characters.")
    return parse_email(email_value), password


def parse_category_fields(body, partial):
    fields = {}
    if not partial or "name" in body:
        fields["name"] = parse_text(body.get("name"), "name", 40, required=True)
    if not partial or "description" in body:
        fields["description"] = parse_text(
            body.get("description"),
            "description",
            200,
            required=False,
            allow_newlines=True,
        )
    return fields


def parse_habit_fields(body, partial):
    fields = {}
    if not partial or "name" in body:
        fields["name"] = parse_text(body.get("name"), "name", 120, required=True)
    if not partial or "description" in body:
        fields["description"] = parse_text(
            body.get("description"),
            "description",
            500,
            required=False,
            allow_newlines=True,
        )
    if not partial or "visibility" in body:
        raw = body.get("visibility")
        if raw is None and not partial:
            fields["visibility"] = "private"
        else:
            fields["visibility"] = parse_visibility(raw)
    if not partial or "category_id" in body:
        if "category_id" not in body and not partial:
            fields["category_id"] = None
        else:
            fields["category_id"] = parse_optional_id(body.get("category_id"), "category_id")
    return fields


def parse_checkin_fields(body, partial):
    from app.validate import require_body_date

    fields = {}
    if not partial:
        fields["checked_on"] = require_body_date(body.get("checked_on"), default_today=True)
        fields["note"] = parse_text(body.get("note"), "note", 280, required=False, allow_newlines=True)
        return fields
    if "checked_on" in body:
        checked_on = require_body_date(body.get("checked_on"), default_today=False)
        if checked_on is None:
            raise ApiError(400, "Date must be YYYY-MM-DD, from 2000-01-01 through tomorrow.")
        fields["checked_on"] = checked_on
    if "note" in body:
        fields["note"] = parse_text(body.get("note"), "note", 280, required=False, allow_newlines=True)
    return fields
