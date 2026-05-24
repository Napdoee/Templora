import os
import re

from docx import Document


DEFAULT_TEMPLATE_NAME = 'template undangan bazaar.docx'
PLACEHOLDER_PATTERN = re.compile(r'{{\s*([a-zA-Z0-9_]+)\s*}}')
LEGACY_REPLACEMENTS = {
    'nomor': '022/A/Und/PANPEL-COMPANY-VISIT/HMJ-SI/III/2025',
    'nama': 'Ikatan Alumni Sistem Informasi',
}


def get_default_template_path(base_dir):
    return os.path.join(base_dir, DEFAULT_TEMPLATE_NAME)


def is_docx_file(filename):
    return filename.lower().endswith('.docx')


def replace_in_paragraph(paragraph, old_text, new_text):
    """Replace text in a paragraph while preserving formatting."""
    full_text = paragraph.text
    if old_text not in full_text:
        return False

    runs = paragraph.runs
    if not runs:
        return False

    combined = ''
    run_map = []
    for i, run in enumerate(runs):
        for j, char in enumerate(run.text):
            run_map.append((i, j))
            combined += char

    start_pos = combined.find(old_text)
    if start_pos == -1:
        return False

    end_pos = start_pos + len(old_text)
    start_run_idx = run_map[start_pos][0]
    end_run_idx = run_map[end_pos - 1][0]
    start_char_in_run = run_map[start_pos][1]
    end_char_in_run = run_map[end_pos - 1][1]

    if start_run_idx == end_run_idx:
        run = runs[start_run_idx]
        run.text = run.text[:start_char_in_run] + new_text + run.text[end_char_in_run + 1:]
    else:
        first_run = runs[start_run_idx]
        first_run.text = first_run.text[:start_char_in_run] + new_text

        for mid_idx in range(start_run_idx + 1, end_run_idx):
            runs[mid_idx].text = ''

        last_run = runs[end_run_idx]
        last_run.text = last_run.text[end_char_in_run + 1:]

    return True


def replace_text_in_document(doc, old_text, new_text):
    for paragraph in iter_document_paragraphs(doc):
        while old_text in paragraph.text:
            if not replace_in_paragraph(paragraph, old_text, new_text):
                break


def iter_table_paragraphs(table):
    for row in table.rows:
        for cell in row.cells:
            for paragraph in cell.paragraphs:
                yield paragraph
            for nested_table in cell.tables:
                yield from iter_table_paragraphs(nested_table)


def iter_document_paragraphs(doc):
    for paragraph in doc.paragraphs:
        yield paragraph

    for table in doc.tables:
        yield from iter_table_paragraphs(table)

    for section in doc.sections:
        for paragraph in section.header.paragraphs:
            yield paragraph
        for table in section.header.tables:
            yield from iter_table_paragraphs(table)
        for paragraph in section.footer.paragraphs:
            yield paragraph
        for table in section.footer.tables:
            yield from iter_table_paragraphs(table)


def extract_placeholders_from_text(text):
    return [match.group(1) for match in PLACEHOLDER_PATTERN.finditer(text or '')]


def extract_placeholders(template_path):
    doc = Document(template_path)
    placeholders = []
    seen = set()

    for paragraph in iter_document_paragraphs(doc):
        for field_name in extract_placeholders_from_text(paragraph.text):
            if field_name not in seen:
                seen.add(field_name)
                placeholders.append(field_name)

    return placeholders


def apply_placeholder_values(doc, field_values):
    for paragraph in iter_document_paragraphs(doc):
        matches = list(PLACEHOLDER_PATTERN.finditer(paragraph.text))
        for match in matches:
            token = match.group(0)
            field_name = match.group(1)
            replacement = str(field_values.get(field_name, ''))
            while token in paragraph.text:
                if not replace_in_paragraph(paragraph, token, replacement):
                    break


def apply_legacy_values(doc, field_values):
    for field_name, original_text in LEGACY_REPLACEMENTS.items():
        replacement = str(field_values.get(field_name, ''))
        if replacement:
            replace_text_in_document(doc, original_text, replacement)


def generate_document(template_path, field_values):
    """Generate a document from placeholders or legacy replacements."""
    doc = Document(template_path)

    has_placeholders = False
    for paragraph in iter_document_paragraphs(doc):
        if PLACEHOLDER_PATTERN.search(paragraph.text):
            has_placeholders = True
            break

    if has_placeholders:
        apply_placeholder_values(doc, field_values)
    else:
        apply_legacy_values(doc, field_values)

    return doc
