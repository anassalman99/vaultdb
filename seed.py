"""
Populates a freshly-created database with sample data so you can log in and
click around immediately. Run once after applying schema.sql:

    python seed.py

Sample logins (printed again at the end of the run):
    staff    / staffpass123
    jdoe     / studentpass123   (Jane Doe's own account)
"""
import db
import models
from auth import hash_password
from encryption import encrypt_field, field_aad
from config import config


def run():
    with db.cursor() as cur:
        # Wipe existing data so this script is safely re-runnable in dev.
        cur.execute("TRUNCATE users, enrollments, students, courses RESTART IDENTITY CASCADE")

    key = config.DB_ENCRYPTION_KEY

    # --- courses -----------------------------------------------------------
    courses = [
        ("CS101", "Intro to Computer Science", 3),
        ("CS310", "Applied Cryptography", 3),
        ("MATH210", "Linear Algebra", 4),
        ("HIST150", "World History Since 1900", 3),
    ]
    course_ids = {}
    with db.cursor() as cur:
        for code, title, credits in courses:
            cur.execute(
                "INSERT INTO courses (code, title, credits) VALUES (%s,%s,%s) RETURNING id",
                (code, title, credits),
            )
            course_ids[code] = cur.fetchone()["id"]

    # --- students (national ID / financial aid encrypted before insert) ---
    student_id = models.create_student(
        first_name="Jane",
        last_name="Doe",
        email="jane.doe@university.edu",
        major="Computer Science",
        national_id="123-45-6789",
        financial_aid_amount="8500.00",
    )
    student2_id = models.create_student(
        first_name="Marcus",
        last_name="Lee",
        email="marcus.lee@university.edu",
        major="History",
        national_id="987-65-4321",
        financial_aid_amount="3200.00",
    )

    # --- transcript entries -------------------------------------------------
    models.add_grade(student_id, course_ids["CS101"], "Fall 2025", "A")
    models.add_grade(student_id, course_ids["CS310"], "Spring 2026", "A-")
    models.add_grade(student_id, course_ids["MATH210"], "Fall 2025", "B+")

    models.add_grade(student2_id, course_ids["HIST150"], "Fall 2025", "B")
    models.add_grade(student2_id, course_ids["MATH210"], "Spring 2026", "C+")

    # --- login accounts ------------------------------------------------------
    with db.cursor() as cur:
        cur.execute(
            "INSERT INTO users (username, password_hash, role, student_id) VALUES (%s,%s,%s,%s)",
            ("staff", hash_password("staffpass123"), "staff", None),
        )
        cur.execute(
            "INSERT INTO users (username, password_hash, role, student_id) VALUES (%s,%s,%s,%s)",
            ("jdoe", hash_password("studentpass123"), "student", student_id),
        )
        cur.execute(
            "INSERT INTO users (username, password_hash, role, student_id) VALUES (%s,%s,%s,%s)",
            ("mlee", hash_password("studentpass123"), "student", student2_id),
        )

    print("Seed complete.")
    print("  staff login  -> username: staff   password: staffpass123")
    print("  student login-> username: jdoe    password: studentpass123  (Jane Doe)")
    print("  student login-> username: mlee    password: studentpass123  (Marcus Lee)")


if __name__ == "__main__":
    run()
