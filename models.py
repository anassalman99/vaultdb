import db
from config import config
from encryption import encrypt_field, decrypt_field, field_aad


# ---------------------------------------------------------------- users ----

def get_user_by_username(username: str):
    with db.cursor() as cur:
        cur.execute("SELECT * FROM users WHERE username = %s", (username,))
        return cur.fetchone()


def get_user_by_id(user_id: int):
    with db.cursor() as cur:
        cur.execute("SELECT * FROM users WHERE id = %s", (user_id,))
        return cur.fetchone()


# ------------------------------------------------------------- students ----

def _decrypt_student(row: dict) -> dict:
    """Takes a raw DB row and returns a dict with sensitive fields decrypted.
    Only ever call this for a request that is already authorized to see the
    plaintext -- decryption is a privileged operation, not a display step."""
    key = config.DB_ENCRYPTION_KEY
    out = dict(row)
    out["national_id"] = decrypt_field(
        row["national_id_enc"], key, field_aad("students", "national_id", row["id"])
    )
    out["financial_aid_amount"] = decrypt_field(
        row["financial_aid_enc"], key, field_aad("students", "financial_aid", row["id"])
    )
    del out["national_id_enc"]
    del out["financial_aid_enc"]
    return out


def search_students(query: str):
    """Staff-only search. Returns NON-sensitive fields only -- callers that
    need national ID / financial aid must fetch the individual record, which
    keeps decryption calls minimal and auditable."""
    like = f"%{query}%"
    with db.cursor() as cur:
        cur.execute(
            """
            SELECT id, first_name, last_name, email, major
            FROM students
            WHERE first_name ILIKE %s OR last_name ILIKE %s OR email ILIKE %s
            ORDER BY last_name, first_name
            LIMIT 50
            """,
            (like, like, like),
        )
        return cur.fetchall()


def get_student(student_id: int):
    """Returns the full, decrypted record. Caller is responsible for having
    already checked the requester is authorized (staff, or this student)."""
    with db.cursor() as cur:
        cur.execute("SELECT * FROM students WHERE id = %s", (student_id,))
        row = cur.fetchone()
    return _decrypt_student(row) if row else None


def create_student(first_name, last_name, email, major, national_id, financial_aid_amount):
    key = config.DB_ENCRYPTION_KEY
    with db.cursor() as cur:
        # Insert first to get the id, then encrypt-bind to it, then fill in
        # the encrypted columns. Simpler alternative: reserve id via sequence.
        cur.execute("SELECT nextval(pg_get_serial_sequence('students','id')) AS id")
        new_id = cur.fetchone()["id"]

        national_id_enc = encrypt_field(
            national_id, key, field_aad("students", "national_id", new_id)
        )
        financial_aid_enc = encrypt_field(
            str(financial_aid_amount), key, field_aad("students", "financial_aid", new_id)
        )

        cur.execute(
            """
            INSERT INTO students
                (id, first_name, last_name, email, major, national_id_enc, financial_aid_enc)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            RETURNING id
            """,
            (new_id, first_name, last_name, email, major, national_id_enc, financial_aid_enc),
        )
        return cur.fetchone()["id"]


def update_student(student_id: int, fields: dict):
    """`fields` may include first_name, last_name, email, major,
    national_id, financial_aid_amount. Sensitive fields are re-encrypted
    with a fresh nonce; non-sensitive fields are written as-is."""
    key = config.DB_ENCRYPTION_KEY
    set_clauses, params = [], []

    plain_cols = {"first_name", "last_name", "email", "major"}
    for col in plain_cols:
        if col in fields:
            set_clauses.append(f"{col} = %s")
            params.append(fields[col])

    if "national_id" in fields:
        set_clauses.append("national_id_enc = %s")
        params.append(
            encrypt_field(
                fields["national_id"], key, field_aad("students", "national_id", student_id)
            )
        )
    if "financial_aid_amount" in fields:
        set_clauses.append("financial_aid_enc = %s")
        params.append(
            encrypt_field(
                str(fields["financial_aid_amount"]),
                key,
                field_aad("students", "financial_aid", student_id),
            )
        )

    if not set_clauses:
        return
    set_clauses.append("updated_at = now()")
    params.append(student_id)

    with db.cursor() as cur:
        cur.execute(
            f"UPDATE students SET {', '.join(set_clauses)} WHERE id = %s", params
        )


# ---------------------------------------------------------- transcripts ----

def list_courses():
    with db.cursor() as cur:
        cur.execute("SELECT * FROM courses ORDER BY code")
        return cur.fetchall()


def get_transcript(student_id: int):
    key = config.DB_ENCRYPTION_KEY
    with db.cursor() as cur:
        cur.execute(
            """
            SELECT e.id, e.term, e.grade_enc, c.code, c.title, c.credits
            FROM enrollments e
            JOIN courses c ON c.id = e.course_id
            WHERE e.student_id = %s
            ORDER BY e.term, c.code
            """,
            (student_id,),
        )
        rows = cur.fetchall()

    transcript = []
    for row in rows:
        entry = dict(row)
        entry["grade"] = decrypt_field(
            row["grade_enc"], key, field_aad("enrollments", "grade", row["id"])
        )
        del entry["grade_enc"]
        transcript.append(entry)
    return transcript


def add_grade(student_id: int, course_id: int, term: str, grade: str):
    key = config.DB_ENCRYPTION_KEY
    with db.cursor() as cur:
        cur.execute(
            "SELECT nextval(pg_get_serial_sequence('enrollments','id')) AS id"
        )
        new_id = cur.fetchone()["id"]
        grade_enc = encrypt_field(grade, key, field_aad("enrollments", "grade", new_id))
        cur.execute(
            """
            INSERT INTO enrollments (id, student_id, course_id, term, grade_enc)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING id
            """,
            (new_id, student_id, course_id, term, grade_enc),
        )
        return cur.fetchone()["id"]
