import os
import tempfile
import unittest

from docx import Document

from services.generation_service import generate_documents


class GenerationServiceTests(unittest.TestCase):
    def create_template(self):
        temp_dir = tempfile.TemporaryDirectory()
        path = os.path.join(temp_dir.name, 'template.docx')
        doc = Document()
        doc.add_paragraph('Kepada {{nama_tujuan}}')
        doc.add_paragraph('Tempat {{tempat}}')
        doc.save(path)
        self.addCleanup(temp_dir.cleanup)
        return path

    def test_generate_documents_uses_arbitrary_entry_fields(self):
        template_path = self.create_template()
        output_dir = tempfile.mkdtemp()
        self.addCleanup(lambda: os.path.isdir(output_dir) and __import__('shutil').rmtree(output_dir))

        files = generate_documents(
            [{'nama_penerima': 'BEM Fakultas', 'lokasi_acara': 'Aula Utama'}],
            output_dir,
            template_path,
            {
                'nama_tujuan': {'source': 'entry', 'field': 'nama_penerima'},
                'tempat': {'source': 'entry', 'field': 'lokasi_acara'},
            },
        )

        self.assertEqual(len(files), 1)
        generated = Document(os.path.join(output_dir, files[0]))
        text = '\n'.join(paragraph.text for paragraph in generated.paragraphs)
        self.assertIn('Kepada BEM Fakultas', text)
        self.assertIn('Tempat Aula Utama', text)


if __name__ == '__main__':
    unittest.main()
