import os
import tempfile
import unittest

from docx import Document

from app import app


class AppFlowTests(unittest.TestCase):
    def create_template(self):
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        path = os.path.join(temp_dir.name, 'template.docx')
        doc = Document()
        doc.add_paragraph('Halo {{nama}}')
        doc.add_paragraph('Jabatan {{jabatan}}')
        doc.save(path)
        return path

    def test_upload_template_and_generate(self):
        template_path = self.create_template()
        client = app.test_client()

        with open(template_path, 'rb') as handle:
            response = client.post('/upload-template', data={'file': (handle, 'template.docx')}, content_type='multipart/form-data')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()['template']['placeholders'], ['nama', 'jabatan'])

        generate_response = client.post('/generate', json={
            'entries': [{'nama': 'Budi', 'jabatan': 'Ketua'}],
            'field_bindings': {
                'nama': {'source': 'entry', 'field': 'nama'},
                'jabatan': {'source': 'entry', 'field': 'jabatan'},
            }
        })
        self.assertEqual(generate_response.status_code, 200)
        self.assertEqual(generate_response.get_json()['count'], 1)

    def test_active_template_endpoint(self):
        client = app.test_client()
        response = client.get('/active-template')
        self.assertEqual(response.status_code, 200)
        self.assertIn('template', response.get_json())

    def test_upload_text_endpoint(self):
        client = app.test_client()
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        path = os.path.join(temp_dir.name, 'data.txt')
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write('Budi,Ketua\nSinta,Sekretaris')

        with open(path, 'rb') as handle:
            response = client.post('/upload-text', data={'file': (handle, 'data.txt')}, content_type='multipart/form-data')

        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertEqual(payload['count'], 2)
        self.assertEqual(payload['fields'], ['kolom1', 'kolom2'])
        self.assertEqual(payload['data'][0]['kolom1'], 'Budi')


if __name__ == '__main__':
    unittest.main()
