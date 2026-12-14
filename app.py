from __future__ import annotations

import os
import uuid
from pathlib import Path

from flask import Flask, abort, flash, redirect, render_template, request, send_file, url_for
from werkzeug.exceptions import RequestEntityTooLarge
from werkzeug.utils import secure_filename

from config import Config
from database import db
from database.models import ApplicationSetting, FileOperation
from encryption.decrypt import decrypt_bytes
from encryption.encrypt import encrypt_bytes


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    for key in ("UPLOAD_FOLDER", "ENCRYPTED_FOLDER", "DECRYPTED_FOLDER", "INSTANCE_FOLDER"):
        Path(app.config[key]).mkdir(parents=True, exist_ok=True)

    db.init_app(app)
    with app.app_context():
        db.create_all()
        if db.session.get(ApplicationSetting, "app_name") is None:
            db.session.add(ApplicationSetting(key="app_name", value="CipherSafe"))
            db.session.commit()

    def write_upload(file_storage) -> tuple[Path, str]:
        original_name = secure_filename(file_storage.filename or "") or "uploaded-file"
        if len(original_name) > 180:
            stem, suffix = os.path.splitext(original_name)
            original_name = f"{stem[:160]}{suffix[:20]}"
        temporary_path = Path(app.config["UPLOAD_FOLDER"]) / f"{uuid.uuid4().hex}_{original_name}"
        file_storage.save(temporary_path)
        return temporary_path, original_name

    def record_operation(operation: str, input_name: str, output_name: str,
                         output_path: Path, input_size: int, output_size: int) -> FileOperation:
        record = FileOperation(
            token=uuid.uuid4().hex + uuid.uuid4().hex,
            operation=operation,
            input_filename=input_name,
            output_filename=output_name,
            output_path=str(output_path.resolve()),
            input_size=input_size,
            output_size=output_size,
        )
        db.session.add(record)
        db.session.commit()
        return record

    @app.get("/")
    def index():
        encrypted_count = FileOperation.query.filter_by(operation="encrypt").count()
        decrypted_count = FileOperation.query.filter_by(operation="decrypt").count()
        recent = FileOperation.query.order_by(FileOperation.created_at.desc()).limit(6).all()
        return render_template("index.html", encrypted_count=encrypted_count,
                               decrypted_count=decrypted_count, recent=recent)

    @app.route("/encrypt", methods=["GET", "POST"])
    def encrypt_file():
        if request.method == "GET":
            return render_template("encrypt.html")
        upload = request.files.get("file")
        password = request.form.get("password", "")
        if upload is None or not upload.filename:
            flash("Choose a file to encrypt.", "error")
            return render_template("encrypt.html"), 400
        if not password:
            flash("Enter a password.", "error")
            return render_template("encrypt.html"), 400

        temp_path, safe_name = write_upload(upload)
        try:
            plaintext = temp_path.read_bytes()
            encrypted = encrypt_bytes(plaintext, password, safe_name)
            output_name = f"{Path(safe_name).stem or 'encrypted'}.fet"
            output_path = Path(app.config["ENCRYPTED_FOLDER"]) / f"{uuid.uuid4().hex}.fet"
            output_path.write_bytes(encrypted)
            record = record_operation("encrypt", safe_name, output_name, output_path,
                                      len(plaintext), len(encrypted))
        except (ValueError, OSError) as exc:
            flash(str(exc) or "Encryption failed.", "error")
            return render_template("encrypt.html"), 400
        finally:
            temp_path.unlink(missing_ok=True)
        return render_template("encrypt.html", operation=record)

    @app.route("/decrypt", methods=["GET", "POST"])
    def decrypt_file():
        if request.method == "GET":
            return render_template("decrypt.html")
        upload = request.files.get("file")
        password = request.form.get("password", "")
        if upload is None or not upload.filename:
            flash("Choose an encrypted .fet file.", "error")
            return render_template("decrypt.html"), 400
        if not password:
            flash("Enter the password used to encrypt this file.", "error")
            return render_template("decrypt.html"), 400

        temp_path, safe_name = write_upload(upload)
        try:
            encrypted = temp_path.read_bytes()
            restored_name, plaintext = decrypt_bytes(encrypted, password)
            safe_output_name = secure_filename(restored_name) or "decrypted-file"
            output_path = Path(app.config["DECRYPTED_FOLDER"]) / f"{uuid.uuid4().hex}_{safe_output_name}"
            output_path.write_bytes(plaintext)
            record = record_operation("decrypt", safe_name, safe_output_name, output_path,
                                      len(encrypted), len(plaintext))
        except (ValueError, OSError) as exc:
            flash(str(exc) or "Decryption failed.", "error")
            return render_template("decrypt.html"), 400
        finally:
            temp_path.unlink(missing_ok=True)
        return render_template("decrypt.html", operation=record)

    @app.get("/history")
    def history():
        operations = FileOperation.query.order_by(FileOperation.created_at.desc()).all()
        return render_template("history.html", operations=operations)

    @app.get("/download/<token>")
    def download_file(token: str):
        record = FileOperation.query.filter_by(token=token).first_or_404()
        allowed_folder = Path(app.config[
            "ENCRYPTED_FOLDER" if record.operation == "encrypt" else "DECRYPTED_FOLDER"
        ]).resolve()
        output_path = Path(record.output_path).resolve()
        if output_path.parent != allowed_folder or not output_path.is_file():
            abort(404)
        return send_file(output_path, as_attachment=True, download_name=record.output_filename)

    @app.errorhandler(RequestEntityTooLarge)
    def too_large(_error):
        flash("The selected file exceeds the configured upload size limit.", "error")
        return redirect(request.referrer or url_for("index")), 413

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host=os.environ.get("HOST", "127.0.0.1"),
            port=int(os.environ.get("PORT", "5000")),
            debug=os.environ.get("FLASK_DEBUG", "0") == "1")
