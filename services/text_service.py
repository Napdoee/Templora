import csv
import io


def build_column_fields(column_count):
    return [f'kolom{index}' for index in range(1, column_count + 1)]


def parse_text_content(content):
    lines = [line for line in content.splitlines() if line.strip()]
    if not lines:
        return {'rows': [], 'fields': []}

    reader = csv.reader(io.StringIO('\n'.join(lines)), skipinitialspace=True)
    parsed_rows = [row for row in reader if any(cell.strip() for cell in row)]
    if not parsed_rows:
        return {'rows': [], 'fields': []}

    column_count = max(len(row) for row in parsed_rows)
    fields = build_column_fields(column_count)

    rows = []
    for row in parsed_rows:
        padded = list(row) + [''] * (column_count - len(row))
        entry = {field: value.strip() for field, value in zip(fields, padded)}
        if any(value for value in entry.values()):
            rows.append(entry)

    return {
        'rows': rows,
        'fields': fields,
    }


def parse_text_file(file_path):
    with open(file_path, 'r', encoding='utf-8-sig') as handle:
        return parse_text_content(handle.read())
