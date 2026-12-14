"""Authenticated decryption for files produced by :mod:`encryption.encrypt`."""

import struct

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from encryption.encrypt import HEADER_LENGTH, MAGIC, NONCE_LENGTH, SALT_LENGTH, derive_key


def decrypt_bytes(encrypted_data: bytes, password: str) -> tuple[str, bytes]:
    if not isinstance(encrypted_data, bytes) or len(encrypted_data) < HEADER_LENGTH + 18 + 16:
        raise ValueError("This file is not a valid encrypted project file.")
    if encrypted_data[:len(MAGIC)] != MAGIC:
        raise ValueError("This file is not a valid .fet encrypted file.")

    offset = len(MAGIC)
    iterations = struct.unpack(">I", encrypted_data[offset:offset + 4])[0]
    offset += 4
    salt = encrypted_data[offset:offset + SALT_LENGTH]
    offset += SALT_LENGTH
    nonce = encrypted_data[offset:offset + NONCE_LENGTH]
    offset += NONCE_LENGTH

    key = derive_key(password, salt, iterations)
    try:
        payload = AESGCM(key).decrypt(nonce, encrypted_data[offset:], MAGIC)
    except InvalidTag as exc:
        raise ValueError("Incorrect password or damaged encrypted file.") from exc

    if len(payload) < 2:
        raise ValueError("Encrypted file payload is incomplete.")
    name_length = struct.unpack(">H", payload[:2])[0]
    if len(payload) < 2 + name_length:
        raise ValueError("Encrypted file metadata is incomplete.")
    try:
        original_name = payload[2:2 + name_length].decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError("Encrypted file metadata is invalid.") from exc
    return original_name or "decrypted-file", payload[2 + name_length:]
