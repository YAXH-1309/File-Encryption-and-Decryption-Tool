# CipherSafe: File Encryption and Decryption Tool

A beginner-friendly cybersecurity project built with Python, Flask, SQLite, and the `cryptography` library. It encrypts files with AES-256-GCM and derives keys from passwords using PBKDF2-HMAC-SHA256.

## Features

- Encrypt and decrypt arbitrary files through a responsive Flask dashboard.
- Generate a fresh random salt and nonce for every encryption.
- Authenticate ciphertext before writing any decrypted output.
- Keep the original filename inside the encrypted payload.
- Record successful operation metadata in a local SQLite database. Passwords and file contents are never written to the history table.
- Download encrypted and restored outputs from the activity history.

## Project structure

```text
file-encryption-tool/
├── app.py
├── config.py
├── requirements.txt
├── encryption/
│   ├── __init__.py
│   ├── encrypt.py
│   └── decrypt.py
├── database/
│   ├── __init__.py
│   └── models.py
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── encrypt.html
│   ├── decrypt.html
│   └── history.html
├── static/
│   ├── css/style.css
│   └── js/script.js
├── uploads/
├── encrypted_files/
├── decrypted_files/
├── tests/
│   ├── test_encryption.py
│   └── test_decryption.py
├── instance/
│   └── database.db  # created automatically on first run
└── README.md
```

## Requirements

- Python 3.10 or later
- A modern web browser

## Install and run

From the project folder:

```bash
python -m venv .venv
```

Activate the environment, then install dependencies:

```bash
# Windows PowerShell
.venv\Scripts\Activate.ps1

# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
python app.py
```

Open <http://127.0.0.1:5000> in your browser. Flask creates the SQLite database on first launch. The default maximum upload is 128 MiB; set `MAX_CONTENT_LENGTH` to change it. Set `FLASK_SECRET_KEY` to a stable random value before using the app across restarts.

## How to use

1. Choose **Encrypt file**, select a file, and enter a strong password.
2. Download the `.fet` encrypted file and store it somewhere safe.
3. To restore it, choose **Decrypt file**, select the `.fet` file, and enter the same password.
4. Download the restored file. Successful operations appear in **Activity history**.

If the password is lost, the encrypted file cannot be recovered. Keep an independent backup of important source files.

## Encrypted file format

The `.fet` container contains a magic/version marker, PBKDF2 iteration count, 16-byte random salt, 12-byte random nonce, and AES-GCM ciphertext with its authentication tag. The original filename is stored inside the authenticated ciphertext. PBKDF2-HMAC-SHA256 derives a 256-bit AES key from the password and salt.

Decryption authenticates the complete payload before writing the restored file. A wrong password, altered header, or modified ciphertext fails without producing a partial output.

## Security notes

- This is an educational, single-user local application. Run it on `127.0.0.1`; it has no user login or per-user authorization and is not intended to be exposed to the public internet.
- The application handles file bytes in memory, so large files are bounded by the upload limit. Chunked authenticated encryption is a possible future enhancement.
- Uploaded temporary files are removed after processing. Encrypted and decrypted outputs remain in their respective folders; remove them when no longer needed. Decrypted outputs are plaintext.
- Keep passwords private. The app does not store passwords or offer password recovery.
- Use HTTPS, authentication, user-isolated storage, CSRF protection, and deployment hardening before adapting this educational code for a networked service.

## Tests

The `tests/` directory includes encryption and decryption checks for round-trip recovery, fresh random outputs, incorrect passwords, and tampering. To run them after installing dependencies:

```bash
pytest
```

## Future improvements

- Chunked authenticated encryption for larger files.
- Optional user accounts and per-user file isolation.
- Stronger file lifecycle controls and configurable output cleanup.
- Password generator and improved operational logging.
