import os

from services.file_service import build_output_filename, reset_directory
from services.template_service import generate_document


def resolve_entry_value(binding, entry):
    source = binding.get('source', 'entry')
    if source == 'static':
        return binding.get('value', '')

    entry_field = binding.get('field', '')
    return entry.get(entry_field, '')


def build_field_values(entry, field_bindings):
    field_values = {}
    for placeholder, binding in field_bindings.items():
        field_values[placeholder] = resolve_entry_value(binding, entry)

    # Preserve current behavior for the default template.
    field_values.setdefault('nama', entry.get('nama', '').strip())
    field_values.setdefault('nomor', entry.get('nomor', '').strip())
    return field_values


def pick_output_name(entry, field_values, index):
    candidates = [
        entry.get('nama', ''),
        field_values.get('nama_tujuan', ''),
        field_values.get('nama', ''),
        field_values.get('tujuan', ''),
    ]
    candidates.extend(entry.values())
    candidates.extend(field_values.values())

    for value in candidates:
        text = str(value).strip()
        if text:
            return text

    return f'Dokumen {index}'


def generate_documents(entries, output_dir, template_path, field_bindings=None):
    reset_directory(output_dir)
    field_bindings = field_bindings or {}

    generated_files = []
    for index, entry in enumerate(entries, start=1):
        field_values = build_field_values(entry, field_bindings)
        doc = generate_document(template_path, field_values)
        filename = build_output_filename(pick_output_name(entry, field_values, index))
        filepath = os.path.join(output_dir, filename)
        doc.save(filepath)
        generated_files.append(filename)

    return generated_files
