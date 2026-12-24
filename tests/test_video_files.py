"""Local video staging and browser seeking regression checks."""
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.request import Request, urlopen
from unittest.mock import patch

from typereel.server import LocalServer
from typereel.session import Session


class VideoFileTests(unittest.TestCase):
    def test_picker_selection_does_not_copy_before_user_selects(self):
        with tempfile.TemporaryDirectory() as tmp:
            session = Session(Path(tmp))
            with patch('typereel.session.choose_video', return_value='C:/video.mp4'):
                self.assertEqual(session.select_video({}), {'path': 'C:/video.mp4'})
                self.assertIsNone(session.candidate)
            with patch('typereel.session.choose_video', return_value=None):
                self.assertEqual(session.select_video({}), {'cancelled': True})

    def test_staging_keeps_active_video_and_streams_ranges(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            work = root / 'work'
            work.mkdir()
            first = root / 'first.mp4'
            first.write_bytes(b'0123456789')
            session = Session(work)
            info = session.locate_video({'path': str(first), 'expected': {'name': first.name, 'size': 10}})
            self.assertEqual(info['path'], str(first.resolve()))
            self.assertEqual(info['size'], 10)
            self.assertEqual(len(info['sha256']), 64)
            with self.assertRaises(ValueError):
                session.locate_video({'path': str(first), 'expected': {'size': 10, 'sha256': '0' * 64}})
            info = session.locate_video({'path': str(first), 'expected': info})
            with LocalServer(session) as server:
                thread = threading.Thread(target=server.serve_forever, daemon=True)
                thread.start()
                try:
                    req = Request(server.url + 'candidate-video', headers={'Range': 'bytes=2-5'})
                    with urlopen(req) as response:
                        self.assertEqual(response.status, 206)
                        self.assertEqual(response.headers['Content-Range'], 'bytes 2-5/10')
                        self.assertEqual(response.read(), b'2345')
                    session.commit_video({})
                    with urlopen(server.url + 'source-video') as response:
                        self.assertEqual(response.read(), b'0123456789')
                    with self.assertRaises(ValueError):
                        session.locate_video({'path': str(first), 'expected': {'name': first.name, 'size': 11}})
                    self.assertEqual(session.source.read_bytes(), b'0123456789')
                finally:
                    server.shutdown()
                    thread.join()
