"""Project startup preferences persist independently of temporary sessions."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from typereel.session import Session


class ProjectPreferenceTests(unittest.TestCase):
    def test_preferences_survive_a_new_session_and_invalid_json_is_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch('typereel.session.HOME', root):
                first = Session(root)
                self.assertEqual(first.project_preferences(), {})
                first.save_project_preferences({'reopen': True, 'last': {'script': 'hello'}})
                second = Session(root)
                self.assertEqual(second.project_preferences(),
                                 {'reopen': True, 'last': {'script': 'hello'}})
                (root / 'my-project-state.json').write_text('{', encoding='utf-8')
                self.assertEqual(second.project_preferences(), {})
