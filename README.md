# VaultDB — Field-Level Encrypted Database for Student Records

A working implementation of the proposal: a registrar records system where
national ID, grades, and financial aid amounts are AES-256 encrypted before
they ever touch the database, so a stolen backup, a compromised admin
account, or a misconfigured server exposes only ciphertext.

## Stack

- **Backend:** Python / Flask
- **Database:** PostgreSQL
- **Encryption:** AES-256-GCM via the `cryptography` library
- **Frontend:** server-rendered HTML + vanilla JS (no build step)

## How the two Secure Block requirements are met

**Requirement 1 — AES-256 before write.**
`encryption.py` implements AES-256-GCM. Every write to `national_id_enc`,
`financial_aid_enc`, and `grade_enc` goes through `encrypt_field()` in
`models.py` first — the app never issues an `INSERT`/`UPDATE` with a plaintext
sensitive value. Each field also gets its own random nonce and is bound (via
AEAD associated data) to its exact table/column/row, so a ciphertext copied
into a different field or row simply fails to decrypt. You can check this
yourself:

```bash
psql -d vaultdb -c "SELECT national_id_enc, financial_aid_enc FROM students;"
```

**Requirement 2 — key lives separately.**
The key is read from the `DB_ENCRYPTION_KEY` environment variable
(`config.py`), never hardcoded and never written to a file that's committed —
`.env` is in `.gitignore`. The app refuses to start at all if the variable is
missing. Encryption also happens in the *application*, not with a Postgres
extension like `pgcrypto` — that way even a compromised database admin
account with full SQL access still cannot decrypt anything, since the key
never lives inside Postgres.

## Other things worth knowing about the design

- **Role-based access** is enforced server-side on every route and API
  endpoint (`auth.py`'s `role_required` / `login_required`), not just hidden
  in the UI. Staff can search/view/edit any student; a student account is
  bound to exactly one `students` row and every request is checked against
  that binding — there's no student_id parameter a student can change in the
  URL to see someone else's record. This is enforced regardless of what the
  frontend shows, so it holds even if you skip the UI and call the API
  directly.
- **Passwords** are hashed with Werkzeug's PBKDF2-based hasher — never
  stored or compared in plaintext.
- **The "reveal" toggle** on encrypted fields in the UI is a shoulder-surfing
  mitigation, not a security boundary — the real boundary is server-side
  role checks and the fact that the API only decrypts for a request it has
  already authorized.

## Project layout

```
vaultdb/
  app.py            Flask routes (pages + JSON API)
  config.py         Loads all secrets from the environment
  encryption.py     AES-256-GCM encrypt/decrypt
  db.py             Postgres connection pool
  models.py         All queries; encrypts on write, decrypts on authorized read
  auth.py            Login/session + role-based access decorators
  schema.sql        Database schema
  seed.py           Creates sample staff/student logins and sample data
  requirements.txt
  .env.example      Template for required environment variables
  templates/        login.html, dashboard.html (staff), profile.html (student)
  static/           css/style.css, js/dashboard.js, js/profile.js
```

> ⚠️ **For educational use.** This is a course project demonstrating field-level encryption; see "Beyond this assignment" below before using any of it in production.

## Setup

1. **Install PostgreSQL** if you don't already have it, and create a database + user:
   ```bash
   sudo -u postgres psql -c "CREATE USER vaultdb_app WITH PASSWORD 'pick-a-password';"
   sudo -u postgres psql -c "CREATE DATABASE vaultdb OWNER vaultdb_app;"
   ```

2. **Install Python dependencies:**
   ```bash
   cd vaultdb
   python3 -m venv .venv && source .venv/bin/activate
   pip install -r requirements.txt
   ```

3. **Configure secrets.** Copy the template and fill in real values:
   ```bash
   cp .env.example .env
   ```
   Generate the two required secrets:
   ```bash
   python -c "import secrets; print(secrets.token_hex(32))"                     # FLASK_SECRET_KEY
   python -c "import os,base64; print(base64.b64encode(os.urandom(32)).decode())"  # DB_ENCRYPTION_KEY
   ```
   Paste them into `.env`, along with your `DATABASE_URL` from step 1.

4. **Create the schema and load sample data:**
   ```bash
   psql -d vaultdb -f schema.sql
   python seed.py
   ```

5. **Run it:**
   ```bash
   python app.py
   ```
   Visit `http://127.0.0.1:5000`. Sample logins (printed by `seed.py` too):
   - Staff: `staff` / `staffpass123`
   - Student: `jdoe` / `studentpass123` (Jane Doe)
   - Student: `mlee` / `studentpass123` (Marcus Lee)

   > These credentials and all sample data are fictional and for **local demo only**. Never use them in a real deployment.

## Beyond this assignment

For an actual production deployment you'd want, roughly in priority order:
key rotation and a real secrets manager (AWS Secrets Manager / HashiCorp
Vault) instead of a `.env` file, HTTPS/TLS in front of Flask, a WSGI server
like gunicorn instead of the Flask dev server, rate limiting on `/login`,
and audit logging of who decrypted which record and when.

## License

MIT. See `LICENSE`.
