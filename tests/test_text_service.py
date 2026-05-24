import tempfile
import unittest

from services.text_service import parse_text_content, parse_text_file


class TextServiceTests(unittest.TestCase):
    def test_parse_text_content_maps_columns(self):
        result = parse_text_content('BEM Fakultas,001/UND/2026,Aula Utama\nHIMA,002/UND/2026,Hall')

        self.assertEqual(result['fields'], ['kolom1', 'kolom2', 'kolom3'])
        self.assertEqual(result['rows'][0]['kolom1'], 'BEM Fakultas')
        self.assertEqual(result['rows'][0]['kolom3'], 'Aula Utama')

    def test_parse_text_file_ignores_blank_lines(self):
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        path = f'{temp_dir.name}\\data.txt'
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write('BEM,001\n\nHIMA,002\n')

        result = parse_text_file(path)

        self.assertEqual(len(result['rows']), 2)
        self.assertEqual(result['rows'][1]['kolom2'], '002')
