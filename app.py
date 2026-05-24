import io
import os
import shutil
import zipfile
from uuid import uuid4
from flask import Flask, render_template, request, jsonify, send_file

from services.file_service import (
    build_stored_template_filename,
    build_zip_filename,
    ensure_directories,
)
from services.generation_service import generate_documents
from services.template_service import extract_placeholders, is_docx_file
from services.text_service import parse_text_file

app = Flask(__name__)
app.config["UPLOAD_FOLDER"] = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "uploads"
)
app.config["OUTPUT_FOLDER"] = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "output"
)
app.config["TEMPLATE_FOLDER"] = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "active_template"
)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16MB max

# Ensure directories exist
ensure_directories(
    [
        app.config["UPLOAD_FOLDER"],
        app.config["OUTPUT_FOLDER"],
        app.config["TEMPLATE_FOLDER"],
    ]
)


def get_template_metadata(name, path):
    placeholders = extract_placeholders(path)
    return {
        "name": name,
        "placeholders": placeholders,
    }


def clear_directory(path):
    for entry in os.listdir(path):
        entry_path = os.path.join(path, entry)
        if os.path.isdir(entry_path):
            shutil.rmtree(entry_path)
        else:
            os.remove(entry_path)


def remove_file_if_possible(path):
    if not os.path.exists(path):
        return

    try:
        os.remove(path)
    except PermissionError:
        pass


clear_directory(app.config["TEMPLATE_FOLDER"])


def get_active_template_path():
    candidates = []
    for filename in os.listdir(app.config["TEMPLATE_FOLDER"]):
        candidate = os.path.join(app.config["TEMPLATE_FOLDER"], filename)
        if os.path.isfile(candidate) and is_docx_file(filename):
            candidates.append(candidate)

    if not candidates:
        return None

    return max(candidates, key=os.path.getmtime)


def cleanup_old_templates(active_path):
    for filename in os.listdir(app.config["TEMPLATE_FOLDER"]):
        candidate = os.path.join(app.config["TEMPLATE_FOLDER"], filename)
        if candidate == active_path or not os.path.isfile(candidate):
            continue

        try:
            os.remove(candidate)
        except PermissionError:
            continue


def get_active_template_metadata():
    template_path = get_active_template_path()
    if not template_path:
        return None
    return get_template_metadata(os.path.basename(template_path), template_path)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/active-template")
def get_active_template():
    metadata = get_active_template_metadata()
    return jsonify({"template": metadata})


@app.route("/upload-template", methods=["POST"])
def upload_template():
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "No file selected"}), 400

    if not is_docx_file(file.filename):
        return jsonify({"error": "Template must be .docx format"}), 400

    stored_name = build_stored_template_filename(file.filename)
    filepath = os.path.join(app.config["TEMPLATE_FOLDER"], stored_name)
    file.save(filepath)

    try:
        metadata = get_template_metadata(stored_name, filepath)
    except Exception:
        remove_file_if_possible(filepath)
        return (
            jsonify({"error": "Template DOCX tidak valid atau tidak bisa dibaca"}),
            400,
        )

    if not metadata["placeholders"]:
        remove_file_if_possible(filepath)
        return (
            jsonify(
                {
                    "error": "Template tidak memiliki placeholder seperti {{nama_tujuan}} atau {{nomor_surat}}"
                }
            ),
            400,
        )

    cleanup_old_templates(filepath)

    return jsonify({"template": metadata})


@app.route("/upload-text", methods=["POST"])
def upload_text():
    """Handle TXT file upload and return parsed data."""
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "No file selected"}), 400

    if not file.filename.lower().endswith((".txt", ".csv")):
        return jsonify({"error": "File must be .txt or .csv format"}), 400

    filepath = os.path.join(app.config["UPLOAD_FOLDER"], f"temp_text_{uuid4().hex}.txt")
    file.save(filepath)

    try:
        result = parse_text_file(filepath)
        return jsonify(
            {
                "data": result["rows"],
                "fields": result["fields"],
                "count": len(result["rows"]),
            }
        )
    except Exception as e:
        return jsonify({"error": f"Error parsing text file: {str(e)}"}), 400
    finally:
        remove_file_if_possible(filepath)


@app.route("/generate", methods=["POST"])
def generate():
    """Generate documents from provided data."""
    data = request.json
    if not data or "entries" not in data:
        return jsonify({"error": "No data provided"}), 400

    entries = data["entries"]
    if not entries:
        return jsonify({"error": "No entries to process"}), 400

    field_bindings = data.get("field_bindings", {})

    template_path = get_active_template_path()
    if not template_path:
        return jsonify({"error": "Upload template terlebih dahulu"}), 400

    placeholders = extract_placeholders(template_path)
    missing_bindings = [field for field in placeholders if field not in field_bindings]
    if missing_bindings:
        return (
            jsonify(
                {
                    "error": f'Binding placeholder belum lengkap: {", ".join(missing_bindings)}'
                }
            ),
            400,
        )

    generated_files = generate_documents(
        entries, app.config["OUTPUT_FOLDER"], template_path, field_bindings
    )

    if not generated_files:
        return jsonify({"error": "No valid entries to process"}), 400

    return jsonify(
        {
            "success": True,
            "count": len(generated_files),
            "files": generated_files,
            "template_name": os.path.basename(template_path),
        }
    )


@app.route("/download-all")
def download_all():
    """Download all generated documents as a ZIP file."""
    output_dir = app.config["OUTPUT_FOLDER"]

    if not os.path.exists(output_dir) or not os.listdir(output_dir):
        return jsonify({"error": "No files to download"}), 404

    # Create ZIP in memory
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        for filename in os.listdir(output_dir):
            filepath = os.path.join(output_dir, filename)
            zf.write(filepath, filename)

    zip_buffer.seek(0)

    return send_file(
        zip_buffer,
        mimetype="application/zip",
        as_attachment=True,
        download_name=build_zip_filename(),
    )


@app.route("/download/<filename>")
def download_file(filename):
    """Download a single generated document."""
    filepath = os.path.join(app.config["OUTPUT_FOLDER"], filename)
    if not os.path.exists(filepath):
        return jsonify({"error": "File not found"}), 404

    return send_file(filepath, as_attachment=True)


if __name__ == "__main__":
    # Railway akan memberikan PORT secara otomatis melalui environment variable
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
