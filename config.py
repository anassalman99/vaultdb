"""
Central config. Every secret comes from the environment (populated from a
local .env file in dev, or real environment variables / a secrets manager in
production) -- never from a literal in source code, and .env is git-ignored
so it never reaches version control. This is what satisfies requirement 2 of
the Data-at-Rest secure block: the encryption key lives somewhere separate
from both the database and the codebase.
"""
import os
import sys
import base64

from dotenv import load_dotenv

load_dotenv()  # loads .env if present; real deployments just set env vars directly


def _require(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        sys.exit(
            f"[VaultDB] Missing required environment variable: {name}\n"
            f"Copy .env.example to .env and fill it in (see README.md)."
        )
    return value


class Config:
    # Flask session signing key -- separate from the DB encryption key on purpose.
    # A leak of one should not compromise the other.
    SECRET_KEY = _require("FLASK_SECRET_KEY")

    DATABASE_URL = _require("DATABASE_URL")

    # Base64-encoded 32-byte (256-bit) AES key used for field-level encryption.
    # Generate one with:
    #   python -c "import os,base64;print(base64.b64encode(os.urandom(32)).decode())"
    _raw_enc_key = _require("DB_ENCRYPTION_KEY")

    @property
    def DB_ENCRYPTION_KEY(self) -> bytes:
        try:
            key = base64.b64decode(self._raw_enc_key)
        except Exception:
            sys.exit("[VaultDB] DB_ENCRYPTION_KEY is not valid base64.")
        if len(key) != 32:
            sys.exit(
                f"[VaultDB] DB_ENCRYPTION_KEY must decode to 32 bytes for AES-256, "
                f"got {len(key)}."
            )
        return key


config = Config()
