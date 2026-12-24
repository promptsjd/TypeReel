"""Re-aligning uses the revised transcript with cached speech analysis."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

from typereel.session import Session


class RealignmentTests(unittest.TestCase):
    def test_removing_word_realigns_revised_script_with_cached_audio(self):
        logits = np.full((50, 4), -6, dtype=np.float32)
        logits[:, 0] = 3
        logits[5, 1] = logits[15, 2] = logits[25, 3] = 10
        vocab = {'<blank>': 0, 'a': 1, 'b': 2, 'c': 3}
        data = dict(duration=1, width=720, height=1280, demo=False, limit=8)
        with tempfile.TemporaryDirectory() as tmp:
            session = Session(Path(tmp))
            with patch('typereel.session.audio', return_value=np.ones(16000, dtype='f')), \
                 patch('typereel.session.model.emissions', return_value=logits) as emissions, \
                 patch('typereel.session.model.VOC', vocab):
                first = session.sync({**data, 'script': 'a b c'})
                revised = session.sync({**data, 'script': 'a c'})
        self.assertEqual([w for row in first for w in row['words']], ['a', 'b', 'c'])
        self.assertEqual([w for row in revised for w in row['words']], ['a', 'c'])
        self.assertEqual(emissions.call_count, 1)
        self.assertEqual([t['start'] for row in revised for t in row['tokens']], [.1, .5])
