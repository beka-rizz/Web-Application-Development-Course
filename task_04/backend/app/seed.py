from datetime import datetime, timezone

from sqlalchemy import func, select

from .auth import hash_password
from .database import Base, SessionLocal, engine, wait_for_db
from .models import Attendance, ClassSession, Course, Profile, Student, User

PASSWORD = "demo12345"

INSTRUCTORS = [
    ("demo", "demo@kbtu.kz", "Dana Idrissova", "+7 701 100 0001", "Keeps the attendance board for Web Development."),
    ("nurgul", "nurgul.aman@kbtu.kz", "Nurgul Aman", "+7 701 100 0002", "Teaches databases and likes strict schemas."),
    ("serik", "serik.bolat@kbtu.kz", "Serik Bolat", "+7 701 100 0003", "Runs the algorithms section."),
    ("alina", "alina.cho@kbtu.kz", "Alina Cho", "+7 701 100 0004", "Teaches operating systems."),
    ("damir", "damir.yess@kbtu.kz", "Damir Yess", "+7 701 100 0005", "Covers computer networks."),
    ("zhanar", "zhanar.nur@kbtu.kz", "Zhanar Nur", "+7 701 100 0006", "Teaches discrete mathematics."),
    ("olzhas", "olzhas.kai@kbtu.kz", "Olzhas Kai", "+7 701 100 0007", "Leads the software engineering studio."),
    ("marat", "marat.ulan@kbtu.kz", "Marat Ulan", "+7 701 100 0008", "Teaches mobile development."),
    ("aina", "aina.turs@kbtu.kz", "Aina Turs", "+7 701 100 0009", "Teaches information security."),
    ("ruslan", "ruslan.bek@kbtu.kz", "Ruslan Bek", "+7 701 100 0010", "Teaches data structures."),
]

COURSES = [
    ("Web Development", "WEB301", "HTTP, REST, and relational data"),
    ("Databases", "DB201", "Relational modeling and SQL"),
    ("Algorithms", "ALG220", "Sorting, graphs, and complexity"),
    ("Operating Systems", "OS310", "Processes, memory, and files"),
    ("Computer Networks", "NET240", "TCP, routing, and application protocols"),
    ("Discrete Mathematics", "MATH180", "Logic, sets, and combinatorics"),
    ("Software Engineering", "SE350", "Requirements, testing, and design"),
    ("Mobile Development", "MOB260", "Interfaces for phones and tablets"),
    ("Information Security", "SEC330", "Threats, cryptography, and access control"),
    ("Data Structures", "DS210", "Lists, trees, and hash tables"),
]

STUDENTS = [
    ("Aida", "Serik", "aida.serik@kbtu.kz", "21B001", "WEB301"),
    ("Daniyar", "Kim", "daniyar.kim@kbtu.kz", "21B002", "WEB301"),
    ("Arman", "Bek", "arman.bek@kbtu.kz", "21B003", "WEB301"),
    ("Yerlan", "Omar", "yerlan.omar@kbtu.kz", "21B004", "DB201"),
    ("Assel", "Toleu", "assel.toleu@kbtu.kz", "21B005", "ALG220"),
    ("Timur", "Sadyk", "timur.sadyk@kbtu.kz", "21B006", "OS310"),
    ("Kamila", "Zhan", "kamila.zhan@kbtu.kz", "21B007", "NET240"),
    ("Nurlan", "Ibray", "nurlan.ibray@kbtu.kz", "21B008", "MATH180"),
    ("Diana", "Park", "diana.park@kbtu.kz", "21B009", "SE350"),
    ("Bekzat", "Ali", "bekzat.ali@kbtu.kz", "21B010", "MOB260"),
    ("Sara", "Lee", "sara.lee@kbtu.kz", "21B011", "SEC330"),
    ("Madina", "Nur", "madina.nur@kbtu.kz", "21B012", "DS210"),
]

SESSIONS = [
    ("WEB301", "REST APIs", datetime(2026, 11, 2, 9, 0, tzinfo=timezone.utc)),
    ("WEB301", "SQL joins", datetime(2026, 11, 4, 9, 0, tzinfo=timezone.utc)),
    ("WEB301", "JSON Web Tokens", datetime(2026, 11, 9, 9, 0, tzinfo=timezone.utc)),
    ("DB201", "ER diagrams", datetime(2026, 11, 3, 10, 0, tzinfo=timezone.utc)),
    ("ALG220", "Sorting", datetime(2026, 11, 3, 11, 0, tzinfo=timezone.utc)),
    ("OS310", "Processes", datetime(2026, 11, 4, 10, 0, tzinfo=timezone.utc)),
    ("NET240", "The TCP handshake", datetime(2026, 11, 5, 10, 0, tzinfo=timezone.utc)),
    ("MATH180", "Sets and logic", datetime(2026, 11, 5, 12, 0, tzinfo=timezone.utc)),
    ("SE350", "User stories", datetime(2026, 11, 6, 10, 0, tzinfo=timezone.utc)),
    ("MOB260", "Navigation patterns", datetime(2026, 11, 6, 12, 0, tzinfo=timezone.utc)),
    ("SEC330", "Passwords and hashing", datetime(2026, 11, 7, 10, 0, tzinfo=timezone.utc)),
    ("DS210", "Hash tables", datetime(2026, 11, 7, 12, 0, tzinfo=timezone.utc)),
]

MARKS = [
    ("21B001", "WEB301", "REST APIs", "PRESENT", None),
    ("21B002", "WEB301", "REST APIs", "ABSENT", "Sick"),
    ("21B003", "WEB301", "REST APIs", "LATE", "Arrived 10 minutes late"),
    ("21B001", "WEB301", "SQL joins", "PRESENT", None),
    ("21B002", "WEB301", "SQL joins", "PRESENT", None),
    ("21B003", "WEB301", "SQL joins", "PRESENT", "Asked about foreign keys"),
    ("21B001", "WEB301", "JSON Web Tokens", "PRESENT", None),
    ("21B002", "WEB301", "JSON Web Tokens", "LATE", "Traffic on Al-Farabi"),
    ("21B004", "DB201", "ER diagrams", "PRESENT", None),
    ("21B005", "ALG220", "Sorting", "ABSENT", None),
    ("21B006", "OS310", "Processes", "PRESENT", None),
    ("21B007", "NET240", "The TCP handshake", "PRESENT", None),
    ("21B008", "MATH180", "Sets and logic", "LATE", None),
    ("21B009", "SE350", "User stories", "PRESENT", None),
    ("21B010", "MOB260", "Navigation patterns", "PRESENT", None),
    ("21B011", "SEC330", "Passwords and hashing", "PRESENT", None),
    ("21B012", "DS210", "Hash tables", "ABSENT", "Conference travel"),
]


def insert_seed(db):
    password_hash = hash_password(PASSWORD)
    for username, email, full_name, phone, bio in INSTRUCTORS:
        user = User(username=username, email=email, password_hash=password_hash)
        user.profile = Profile(full_name=full_name, phone=phone, bio=bio)
        db.add(user)

    courses = {}
    for name, code, description in COURSES:
        course = Course(name=name, code=code, description=description)
        db.add(course)
        courses[code] = course
    db.flush()

    students = {}
    for first_name, last_name, email, number, code in STUDENTS:
        student = Student(
            first_name=first_name,
            last_name=last_name,
            email=email,
            student_number=number,
            course_id=courses[code].id,
        )
        db.add(student)
        students[number] = student
    db.flush()

    sessions = {}
    for code, topic, when in SESSIONS:
        class_session = ClassSession(topic=topic, date=when, course_id=courses[code].id)
        db.add(class_session)
        sessions[(code, topic)] = class_session
    db.flush()

    for number, code, topic, status, note in MARKS:
        db.add(
            Attendance(
                status=status,
                note=note,
                student_id=students[number].id,
                session_id=sessions[(code, topic)].id,
            )
        )

    print(
        "Seeded "
        f"{len(INSTRUCTORS)} users, {len(INSTRUCTORS)} profiles, {len(COURSES)} courses, "
        f"{len(STUDENTS)} students, {len(SESSIONS)} sessions, {len(MARKS)} attendances"
    )


def seed_if_empty():
    db = SessionLocal()
    try:
        count = db.scalar(select(func.count()).select_from(User))
        if count:
            print(f"Database already has {count} users, skipping seed")
            return
        insert_seed(db)
        db.commit()
    finally:
        db.close()


def reset_database():
    wait_for_db()
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        insert_seed(db)
        db.commit()
    finally:
        db.close()


if __name__ == "__main__":
    reset_database()
