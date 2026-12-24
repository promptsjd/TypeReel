"""Project files preserve the selected destination and reject conflicting writes."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from typereel.project_store import read_project, select_project, write_project


class ProjectStoreTests(unittest.TestCase):
    def test_save_read_overwrite_and_external_conflict(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'edit.typereel'
            with patch('typereel.project_store.choose_file', return_value=str(path)):
                target = select_project({'mode': 'save'})
            self.assertIsNone(target['revision'])
            saved = write_project({**target, 'project': {'text': 'first'}})
            opened = read_project({'path': str(path)})
            self.assertEqual(opened['project']['text'], 'first')
            saved = write_project({**saved, 'project': {'text': 'second'}})
            self.assertEqual(read_project({'path': str(path)})['project']['text'], 'second')
            path.write_text('{"text":"external"}', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'changed or moved'):
                write_project({**saved, 'project': {'text': 'local'}})
            self.assertEqual(read_project({'path': str(path)})['project']['text'], 'external')

    def test_cancel_and_invalid_file(self):
        with patch('typereel.project_store.choose_file', return_value=None):
            self.assertEqual(select_project({'mode': 'open'}), {'cancelled': True})
        with self.assertRaises(ValueError):
            read_project({'path': 'not-a-project.txt'})
