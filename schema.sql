-- VaultDB schema
-- Sensitive columns (suffixed _enc) hold ONLY ciphertext produced by the
-- application's AES-256-GCM layer (see encryption.py). Postgres itself never
-- sees plaintext national IDs, grades, or aid amounts, and holds no key
-- material. Encryption happens in the application, not via pgcrypto, so that
-- a stolen database dump -- or a compromised DB admin account with full SQL
-- access -- still cannot decrypt anything without the separately-held key.

CREATE TABLE IF NOT EXISTS students (
    id                  SERIAL PRIMARY KEY,
    first_name          VARCHAR(100) NOT NULL,
    last_name           VARCHAR(100) NOT NULL,
    email               VARCHAR(150) UNIQUE NOT NULL,
    major               VARCHAR(100),

    -- Sensitive, encrypted-at-rest fields. Each value is base64(nonce || AES-256-GCM ciphertext).
    national_id_enc     TEXT NOT NULL,
    financial_aid_enc   TEXT NOT NULL,

    created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS courses (
    id      SERIAL PRIMARY KEY,
    code    VARCHAR(20) NOT NULL UNIQUE,
    title   VARCHAR(200) NOT NULL,
    credits INTEGER NOT NULL CHECK (credits > 0)
);

-- A student's transcript: one row per course taken. Grade is encrypted.
CREATE TABLE IF NOT EXISTS enrollments (
    id          SERIAL PRIMARY KEY,
    student_id  INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    course_id   INTEGER NOT NULL REFERENCES courses(id),
    term        VARCHAR(20) NOT NULL,

    -- Sensitive, encrypted-at-rest field: base64(nonce || AES-256-GCM ciphertext).
    grade_enc   TEXT NOT NULL,

    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Login accounts. Staff accounts have student_id = NULL.
-- Student accounts are bound to exactly one students row, which the
-- application uses to enforce "students only see their own record".
CREATE TABLE IF NOT EXISTS users (
    id              SERIAL PRIMARY KEY,
    username        VARCHAR(50) UNIQUE NOT NULL,
    password_hash   VARCHAR(255) NOT NULL,
    role            VARCHAR(20) NOT NULL CHECK (role IN ('staff', 'student')),
    student_id      INTEGER REFERENCES students(id) ON DELETE CASCADE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),

    CONSTRAINT student_role_has_student_id
        CHECK (
            (role = 'student' AND student_id IS NOT NULL) OR
            (role = 'staff' AND student_id IS NULL)
        )
);

CREATE INDEX IF NOT EXISTS idx_students_name ON students (last_name, first_name);
CREATE INDEX IF NOT EXISTS idx_enrollments_student ON enrollments (student_id);
