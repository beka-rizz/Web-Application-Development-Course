from datetime import datetime

from database import Base, SessionLocal, engine
from models import Attendance, Course, Session, Student


def main():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        web = Course(
            name="Web Development",
            code="WEB301",
            description="HTTP, REST, and relational data",
        )
        databases = Course(
            name="Databases",
            code="DB201",
            description="Relational modeling and SQL",
        )
        db.add_all([web, databases])
        db.flush()

        aida = Student(
            first_name="Aida",
            last_name="Serik",
            email="aida.serik@kbtu.kz",
            student_number="21B001",
            course_id=web.id,
        )
        daniyar = Student(
            first_name="Daniyar",
            last_name="Kim",
            email="daniyar.kim@kbtu.kz",
            student_number="21B002",
            course_id=web.id,
        )
        db.add_all([aida, daniyar])
        db.flush()

        lesson = Session(
            topic="REST APIs",
            date=datetime(2026, 11, 10, 9, 0, 0),
            course_id=web.id,
        )
        db.add(lesson)
        db.flush()

        db.add_all(
            [
                Attendance(status="PRESENT", student_id=aida.id, session_id=lesson.id),
                Attendance(status="ABSENT", note="Sick", student_id=daniyar.id, session_id=lesson.id),
            ]
        )
        db.commit()
        print("Seed complete")
    finally:
        db.close()


if __name__ == "__main__":
    main()
