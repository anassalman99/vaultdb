"""
Field-level encryption for data-at-rest.

Requirement 1: national ID, grades, and financial aid amounts must be
AES-256 encrypted before they are written to the database, so anyone who
gets a raw copy of the database (a leaked backup, a compromised admin
account, a misconfigured server) only ever sees ciphertext.

We use AES-256-GCM (authenticated encryption):
- 256-bit key -> AES-256, as required.
- A fresh random 96-bit nonce is generated for every single encryption call
  and stored alongside the ciphertext, so no two encrypted values ever reuse
  a nonce even if the same plaintext (e.g. the same grade "A") is encrypted
  many times.
- GCM's authentication tag means a tampered or corrupted ciphertext fails to
  decrypt instead of silently returning garbage -- integrity, not just
  confidentiality.
- Optional "associated data" (aad) binds a ciphertext to the row/column it
  belongs to, so a ciphertext copied from one field/record into another
  fails to decrypt instead of quietly succeeding with the wrong value.

The key itself never touches this file as a literal -- it's injected from
config.py, which reads it from the environment (requirement 2).
"""
import base64
import os

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

NONCE_SIZE = 12  # 96 bits, the size GCM is designed for


class DecryptionError(Exception):
    """Raised when ciphertext can't be verified/decrypted with the given key and context."""


def encrypt_field(plaintext: str, key: bytes, aad: str | None = None) -> str:
    """Encrypt a single field value. Returns base64(nonce || ciphertext || tag)."""
    aesgcm = AESGCM(key)
    nonce = os.urandom(NONCE_SIZE)
    aad_bytes = aad.encode("utf-8") if aad else None
    ciphertext = aesgcm.encrypt(nonce, plaintext.encode("utf-8"), aad_bytes)
    return base64.b64encode(nonce + ciphertext).decode("ascii")


def decrypt_field(token: str, key: bytes, aad: str | None = None) -> str:
    """Reverse of encrypt_field. Raises DecryptionError on tampered/mismatched data."""
    aesgcm = AESGCM(key)
    try:
        raw = base64.b64decode(token)
        nonce, ciphertext = raw[:NONCE_SIZE], raw[NONCE_SIZE:]
        aad_bytes = aad.encode("utf-8") if aad else None
        plaintext = aesgcm.decrypt(nonce, ciphertext, aad_bytes)
        return plaintext.decode("utf-8")
    except (InvalidTag, ValueError) as exc:
        raise DecryptionError(
            "Could not decrypt field -- wrong key, wrong context, or corrupted data."
        ) from exc


def field_aad(table: str, column: str, record_id) -> str:
    """Builds a consistent associated-data string binding ciphertext to its row/column."""
    return f"{table}:{column}:{record_id}"
