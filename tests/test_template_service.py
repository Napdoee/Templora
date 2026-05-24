import os
import tempfile
import unittest

from docx import Document

from services.template_service import extract_placeholders, generate_document


class TemplateServiceTests(unittest.TestCase):
    def create_docx(self, build_document):
        temp_dir = tempfile.TemporaryDirectory()
        path = os.path.join(temp_dir.name, 'template.docx')
        doc = Document()
        build_document(doc)
        doc.save(path)
        self.addCleanup(temp_dir.cleanup)
        return path

    def test_extract_placeholders_from_paragraphs_tables_and_header(self):
        def build(doc):
            doc.add_paragraph('Halo {{nama_tujuan}}')
            table = doc.add_table(rows=1, cols=1)
            table.cell(0, 0).text = '{{nomor_surat}}'
            doc.sections[0].header.paragraphs[0].text = 'Lokasi: {{tempat}}'

        path = self.create_docx(build)
        placeholders = extract_placeholders(path)

        self.assertEqual(placeholders, ['nama_tujuan', 'nomor_surat', 'tempat'])

    def test_generate_document_replaces_placeholders(self):
        def build(doc):
            paragraph = doc.add_paragraph()
            paragraph.add_run('Yth. ')
            paragraph.add_run('{{nama_')
            paragraph.add_run('tujuan}}')
            doc.add_paragraph('Nomor: {{nomor_surat}}')

        path = self.create_docx(build)
        generated = generate_document(path, {
            'nama_tujuan': 'BEM Fakultas',
            'nomor_surat': '001/UND/2026',
        })

        text = '\n'.join(paragraph.text for paragraph in generated.paragraphs)
        self.assertIn('Yth. BEM Fakultas', text)
        self.assertIn('Nomor: 001/UND/2026', text)

    def test_generate_document_falls_back_to_legacy_replacements(self):
        def build(doc):
            doc.add_paragraph('Nomor: 022/A/Und/PANPEL-COMPANY-VISIT/HMJ-SI/III/2025')
            doc.add_paragraph('Kepada Ikatan Alumni Sistem Informasi')

        path = self.create_docx(build)
        generated = generate_document(path, {
            'nama': 'Himpunan Mahasiswa',
            'nomor': '123/LEGACY/2026',
        })

        text = '\n'.join(paragraph.text for paragraph in generated.paragraphs)
        self.assertIn('123/LEGACY/2026', text)
        self.assertIn('Himpunan Mahasiswa', text)


if __name__ == '__main__':
    unittest.main()
