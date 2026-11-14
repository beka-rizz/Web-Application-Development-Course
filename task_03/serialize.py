from datetime import datetime, timezone


def format_dt(value: datetime) -> str:
    if value.tzinfo is not None:
        value = value.astimezone(timezone.utc).replace(tzinfo=None)
    millis = value.microsecond // 1000
    return value.strftime("%Y-%m-%dT%H:%M:%S.") + f"{millis:03d}Z"


def as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value
    return value.astimezone(timezone.utc).replace(tzinfo=None)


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


def attendance_json(attendance, with_student=False, with_session=False):
    data = {
        "id": attendance.id,
        "status": attendance.status,
        "note": attendance.note,
        "studentId": attendance.student_id,
        "sessionId": attendance.session_id,
        "createdAt": format_dt(attendance.created_at),
        "updatedAt": format_dt(attendance.updated_at),
    }
    if with_student:
        student = attendance.student
        data["student"] = {
            "id": student.id,
            "firstName": student.first_name,
            "lastName": student.last_name,
            "studentNumber": student.student_number,
        }
    if with_session:
        session = attendance.session
        data["session"] = {
            "id": session.id,
            "topic": session.topic,
            "date": format_dt(session.date),
            "courseId": session.course_id,
        }
    return data
