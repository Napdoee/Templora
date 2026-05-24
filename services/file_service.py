import os
import shutil
from datetime import datetime


def ensure_directories(paths):
    for path in paths:
        os.makedirs(path, exist_ok=True)


def reset_directory(path):
    if os.path.exists(path):
        shutil.rmtree(path)
    os.makedirs(path, exist_ok=True)


def sanitize_filename(value):
    return ''.join(c for c in value if c.isalnum() or c in (' ', '-', '_')).strip()


def sanitize_storage_name(value):
    cleaned = ''.join(c for c in value if c.isalnum() or c in (' ', '-', '_', '.')).strip()
    return cleaned or 'template.docx'


def build_output_filename(nama):
    safe_nama = sanitize_filename(nama) or 'Dokumen'
    return f'Dokumen - {safe_nama}.docx'


def build_zip_filename(prefix='Dokumen_Generated'):
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    return f'{prefix}_{timestamp}.zip'


def build_stored_template_filename(original_name):
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    sanitized = sanitize_storage_name(original_name)
    base, ext = os.path.splitext(sanitized)
    ext = ext or '.docx'
    return f'{base}_{timestamp}{ext}'
