import pytest

from encryption.decrypt import decrypt_bytes
from encryption.encrypt import encrypt_bytes


def test_decrypt_restores_filename_and_original_bytes():
    source = b"file contents\x00with binary data"
    encrypted = encrypt_bytes(source, "strong passphrase", "report.bin")

    filename, restored = decrypt_bytes(encrypted, "strong passphrase")

    assert filename == "report.bin"
    assert restored == source


def test_wrong_password_and_tampering_do_not_decrypt():
    encrypted = encrypt_bytes(b"secret", "right password", "secret.txt")

    with pytest.raises(ValueError, match="Incorrect password"):
        decrypt_bytes(encrypted, "wrong password")

    modified = encrypted[:-1] + bytes([encrypted[-1] ^ 1])
    with pytest.raises(ValueError, match="Incorrect password or damaged"):
        decrypt_bytes(modified, "right password")
