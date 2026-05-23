import os
import io
import copy
import zipfile
import shutil
from datetime import datetime
from flask import Flask, render_template, request, jsonify, send_file
from docx import Document
from docx.shared import Cm
from openpyxl import load_workbook

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'uploads')
app.config['OUTPUT_FOLDER'] = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'output')
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max

TEMPLATE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'template undangan bazaar.docx')

# Ensure directories exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['OUTPUT_FOLDER'], exist_ok=True)


def replace_in_paragraph(paragraph, old_text, new_text):
    """Replace text in a paragraph while preserving formatting.
    
    This function handles cases where the target text is split across multiple runs.
    """
    # First, try simple run-by-run replacement
    full_text = paragraph.text
    if old_text not in full_text:
        return False
    
    # Combine all runs text to find the replacement
    runs = paragraph.runs
    if not runs:
        return False
    
    # Strategy: find which runs contain the old_text and replace
    # Build a mapping of character positions to runs
    combined = ''
    run_map = []  # (run_index, char_index_in_run)
    for i, run in enumerate(runs):
        for j, char in enumerate(run.text):
            run_map.append((i, j))
            combined += char
    
    start_pos = combined.find(old_text)
    if start_pos == -1:
        return False
    
    end_pos = start_pos + len(old_text)
    
    # Find which runs are affected
    start_run_idx = run_map[start_pos][0]
    end_run_idx = run_map[end_pos - 1][0]
    
    # Get the starting character position within the first run
    start_char_in_run = run_map[start_pos][1]
    # Get the ending character position within the last run
    end_char_in_run = run_map[end_pos - 1][1]
    
    if start_run_idx == end_run_idx:
        # Simple case: all in one run
        run = runs[start_run_idx]
        run.text = run.text[:start_char_in_run] + new_text + run.text[end_char_in_run + 1:]
    else:
        # Complex case: spans multiple runs
        # Put replacement text in the first run, clear the rest
        first_run = runs[start_run_idx]
        first_run.text = first_run.text[:start_char_in_run] + new_text
        
        # Clear middle runs
        for mid_idx in range(start_run_idx + 1, end_run_idx):
            runs[mid_idx].text = ''
        
        # Trim the last run
        last_run = runs[end_run_idx]
        last_run.text = last_run.text[end_char_in_run + 1:]
    
    return True


def generate_document(nama, nomor_surat, template_path=None):
    """Generate a new document with replaced name and letter number."""
    if template_path is None:
        template_path = TEMPLATE_PATH
    
    doc = Document(template_path)
    
    # # Set page size to F4 (21 cm x 33 cm)
    # for section in doc.sections:
    #     section.page_width = Cm(21)
    #     section.page_height = Cm(33)
    
    # Original values in template
    original_nomor = '022/A/Und/PANPEL-COMPANY-VISIT/HMJ-SI/III/2025'
    original_nama = 'Ikatan Alumni Sistem Informasi'
    
    # Replace in all paragraphs
    for paragraph in doc.paragraphs:
        replace_in_paragraph(paragraph, original_nomor, nomor_surat)
        replace_in_paragraph(paragraph, original_nama, nama)
    
    # Also check tables
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    replace_in_paragraph(paragraph, original_nomor, nomor_surat)
                    replace_in_paragraph(paragraph, original_nama, nama)
    
    return doc


def parse_excel(file_path):
    """Parse Excel file to extract name and letter number pairs."""
    wb = load_workbook(file_path, data_only=True)
    ws = wb.active
    
    data = []
    for row in ws.iter_rows(min_row=1, values_only=True):
        # Filter out empty rows
        if row and any(cell is not None for cell in row):
            nama = str(row[0]).strip() if row[0] else ''
            nomor = str(row[1]).strip() if len(row) > 1 and row[1] else ''
            if nama and nomor:
                data.append({'nama': nama, 'nomor': nomor})
    
    return data


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/upload-excel', methods=['POST'])
def upload_excel():
    """Handle Excel file upload and return parsed data."""
    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    if not file.filename.endswith(('.xlsx', '.xls')):
        return jsonify({'error': 'File must be .xlsx or .xls format'}), 400
    
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], 'temp_excel.xlsx')
    file.save(filepath)
    
    try:
        data = parse_excel(filepath)
        return jsonify({'data': data, 'count': len(data)})
    except Exception as e:
        return jsonify({'error': f'Error parsing Excel: {str(e)}'}), 400
    finally:
        if os.path.exists(filepath):
            os.remove(filepath)


@app.route('/generate', methods=['POST'])
def generate():
    """Generate documents from provided data."""
    data = request.json
    if not data or 'entries' not in data:
        return jsonify({'error': 'No data provided'}), 400
    
    entries = data['entries']
    if not entries:
        return jsonify({'error': 'No entries to process'}), 400
    
    # Clean output folder
    output_dir = app.config['OUTPUT_FOLDER']
    if os.path.exists(output_dir):
        shutil.rmtree(output_dir)
    os.makedirs(output_dir, exist_ok=True)
    
    generated_files = []
    
    for i, entry in enumerate(entries):
        nama = entry.get('nama', '').strip()
        nomor = entry.get('nomor', '').strip()
        
        if not nama or not nomor:
            continue
        
        doc = generate_document(nama, nomor)
        
        # Sanitize filename
        safe_nama = "".join(c for c in nama if c.isalnum() or c in (' ', '-', '_')).strip()
        filename = f"Undangan - {safe_nama}.docx"
        filepath = os.path.join(output_dir, filename)
        
        doc.save(filepath)
        generated_files.append(filename)
    
    if not generated_files:
        return jsonify({'error': 'No valid entries to process'}), 400
    
    return jsonify({
        'success': True,
        'count': len(generated_files),
        'files': generated_files
    })


@app.route('/download-all')
def download_all():
    """Download all generated documents as a ZIP file."""
    output_dir = app.config['OUTPUT_FOLDER']
    
    if not os.path.exists(output_dir) or not os.listdir(output_dir):
        return jsonify({'error': 'No files to download'}), 404
    
    # Create ZIP in memory
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zf:
        for filename in os.listdir(output_dir):
            filepath = os.path.join(output_dir, filename)
            zf.write(filepath, filename)
    
    zip_buffer.seek(0)
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    return send_file(
        zip_buffer,
        mimetype='application/zip',
        as_attachment=True,
        download_name=f'Undangan_Bazaar_{timestamp}.zip'
    )


@app.route('/download/<filename>')
def download_file(filename):
    """Download a single generated document."""
    filepath = os.path.join(app.config['OUTPUT_FOLDER'], filename)
    if not os.path.exists(filepath):
        return jsonify({'error': 'File not found'}), 404
    
    return send_file(filepath, as_attachment=True)


if __name__ == '__main__':
    app.run(debug=True, port=5000)
