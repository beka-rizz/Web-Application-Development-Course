from datetime import datetime, timezone


def format_dt(value: datetime) -> str:
    if value.tzinfo is not None:
        value = value.astimezone(timezone.utc).replace(tzinfo=None)
    millis = value.microsecond // 1000
    return value.strftime("%Y-%m-%dT%H:%M:%S.") + f"{millis:03d}Z"


def as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def user_json(user):
    profile = user.profile
    return {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "createdAt": format_dt(user.created_at),
        "updatedAt": format_dt(user.updated_at),
        "profile": None
        if profile is None
        else {
            "id": profile.id,
            "fullName": profile.full_name,
            "phone": profile.phone,
            "bio": profile.bio,
        },
    }


def profile_json(profile):
    return {
        "id": profile.id,
        "userId": profile.user_id,
        "fullName": profile.full_name,
        "phone": profile.phone,
        "bio": profile.bio,
        "createdAt": format_dt(profile.created_at),
        "updatedAt": format_dt(profile.updated_at),
        "user": {
            "id": profile.user.id,
            "username": profile.user.username,
            "email": profile.user.email,
        },
    }


def course_json(course, with_count=False):
    data = {
        "id": course.id,
        "name": course.name,
        "code": course.code,
        "description": course.description,
        "createdAt": format_dt(course.created_at),
        "updatedAt": format_dt(course.updated_at),
    }
    if with_count:
        data["_count"] = {
            "students": len(course.students),
            "sessions": len(course.sessions),
        }
    return data


def student_json(student, with_course=False):
    data = {
        "id": student.id,
        "firstName": student.first_name,
        "lastName": student.last_name,
        "email": student.email,
        "studentNumber": student.student_number,
        "courseId": student.course_id,
        "createdAt": format_dt(student.created_at),
        "updatedAt": format_dt(student.updated_at),
    }
    if with_course:
        data["course"] = {
            "id": student.course.id,
            "name": student.course.name,
            "code": student.course.code,
        }
    return data


def session_json(session, with_count=False, with_course=False):
    data = {
        "id": session.id,
        "topic": session.topic,
        "date": format_dt(session.date),
        "courseId": session.course_id,
        "createdAt": format_dt(session.created_at),
        "updatedAt": format_dt(session.updated_at),
    }
    if with_course:
        data["course"] = {
            "id": session.course.id,
            "name": session.course.name,
            "code": session.course.code,
        }
    if with_count:
        data["_count"] = {"attendances": len(session.attendances)}
    return data


def attendance_json(attendance):
    student = attendance.student
    session = attendance.session
    return {
        "id": attendance.id,
        "status": attendance.status,
        "note": attendance.note,
        "studentId": attendance.student_id,
        "sessionId": attendance.session_id,
        "createdAt": format_dt(attendance.created_at),
        "updatedAt": format_dt(attendance.updated_at),
        "student": {
            "id": student.id,
            "firstName": student.first_name,
            "lastName": student.last_name,
            "studentNumber": student.student_number,
        },
        "session": {
            "id": session.id,
            "topic": session.topic,
            "date": format_dt(session.date),
            "courseId": session.course_id,
        },
    }
