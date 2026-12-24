"""Exercise transparent export through the real video encoder and decoder."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import numpy as np

from typereel.export import encode
from typereel.media import FF, FLAGS


@unittest.skipUnless(FF and (Path(FF).exists() or shutil.which(FF)), "FFmpeg is unavailable")
class TransparentExportTests(unittest.TestCase):
    def test_alpha_frames_and_progressive_timing(self):
        row = dict(words=['Hello', 'world'], focus=1, start=.2, end=.8,
                   demoStarts=[.2, .5])
        settings = dict(progressive=True, style='Editorial', scale=100, pos=65,
                        accent='#ffdf8b')
        with tempfile.TemporaryDirectory() as tmp:
            result = encode(None, Path(tmp), [row], 1, 160, 240, settings,
                            lambda message: None, alpha=True)
            frames = subprocess.check_output(
                [FF, '-v', 'error', '-i', str(result), '-f', 'rawvideo',
                 '-pix_fmt', 'rgba', '-'], creationflags=FLAGS)
        pixels = np.frombuffer(frames, dtype=np.uint8).reshape(-1, 240, 160, 4)
        self.assertEqual(len(pixels), 30)
        self.assertFalse(pixels[2, :, :, 3].any())
        self.assertTrue(pixels[9, :, :, 3].any())
        self.assertTrue(pixels[18, :, :, 3].any())
        self.assertFalse(np.array_equal(pixels[9], pixels[18]))
        self.assertFalse(pixels[27, :, :, 3].any())
        self.assertTrue(((pixels[18, :, :, 3] > 0) & (pixels[18, :, :, 3] < 255)).any())

    def test_export_includes_source_audio(self):
        source = Path(__file__).resolve().parents[1] / 'Test' / 'mixed.mp4'
        row = dict(words=['Hello'], focus=0, start=.2, end=.8)
        settings = dict(progressive=False, style='Editorial', scale=100, pos=65,
                        accent='#ffdf8b')
        with tempfile.TemporaryDirectory() as tmp:
            result = encode(source, Path(tmp), [row], 1, 160, 240, settings,
                            lambda message: None, alpha=True, with_audio=True)
            samples = subprocess.check_output(
                [FF, '-v', 'error', '-i', str(result), '-map', '0:a:0', '-f',
                 'f32le', '-ac', '1', '-ar', '16000', '-'], creationflags=FLAGS)
            frame = subprocess.check_output(
                [FF, '-v', 'error', '-i', str(result), '-frames:v', '1', '-f',
                 'rawvideo', '-pix_fmt', 'rgba', '-'], creationflags=FLAGS)
        self.assertGreater(len(samples), 16000)
        self.assertTrue(np.frombuffer(samples, dtype='<f4').any())
        self.assertFalse(np.frombuffer(frame, dtype=np.uint8).reshape(240, 160, 4)[:, :, 3].any())
