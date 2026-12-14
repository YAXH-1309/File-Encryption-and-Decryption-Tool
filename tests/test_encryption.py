from encryption.encrypt import MAGIC, encrypt_bytes


def test_encrypt_creates_versioned_container_and_random_outputs():
    first = encrypt_bytes(b"hello world", "correct horse battery staple", "notes.txt")
    second = encrypt_bytes(b"hello world", "correct horse battery staple", "notes.txt")

    assert first.startswith(MAGIC)
    assert second.startswith(MAGIC)
    assert first != second
