"""Password-based authenticated encryption for file bytes."""

import os
import struct
from pathlib import PurePosixPath

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

MAGIC = b"FETOOL1\0"
SALT_LENGTH = 16
NONCE_LENGTH = 12
KEY_LENGTH = 32
PBKDF2_ITERATIONS = 600_000
HEADER_LENGTH = len(MAGIC) + 4 + SALT_LENGTH + NONCE_LENGTH


def derive_key(password: str, salt: bytes, iterations: int = PBKDF2_ITERATIONS) -> bytes:
    if not isinstance(password, str) or not password:
        raise ValueError("A non-empty password is required.")
    if len(salt) != SALT_LENGTH:
        raise ValueError("Invalid encryption salt.")
    if not 100_000 <= iterations <= 5_000_000:
        raise ValueError("Unsupported key-derivation work factor.")
    kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=KEY_LENGTH,
                     salt=salt, iterations=iterations)
    return kdf.derive(password.encode("utf-8"))


def encrypt_bytes(data: bytes, password: str, original_filename: str) -> bytes:
    """Return FETOOL1 + work factor + salt + nonce + authenticated ciphertext."""
    if not isinstance(data, bytes):
        raise ValueError("File contents must be bytes.")
    safe_name = PurePosixPath((original_filename or "file").replace("\\", "/")).name
    name_bytes = safe_name.encode("utf-8")
    if len(name_bytes) > 65535:
        raise ValueError("Filename is too long.")
    # Keep the original name inside the authenticated ciphertext, where it is private.
    payload = struct.pack(">H", len(name_bytes)) + name_bytes + data
    salt = os.urandom(SALT_LENGTH)
    nonce = os.urandom(NONCE_LENGTH)
    key = derive_key(password, salt)
    header = MAGIC + struct.pack(">I", PBKDF2_ITERATIONS) + salt + nonce
    ciphertext = AESGCM(key).encrypt(nonce, payload, MAGIC)
    return header + ciphertext
