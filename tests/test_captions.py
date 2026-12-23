"""Offline checks for future changes. Run runtime/python.exe -m unittest discover -s tests."""

import unittest

import numpy as np

from typereel.alignment import match
from typereel.captions import captions, reveal_starts
from typereel.rendering import preview_sprite, sprite
from typereel.typography import PRESETS
from typereel.validation import validate


def word(text, start, end):
    return dict(text=text, start=start, end=end, score=0, evidence=1, lineEnd=False)


class TimingTests(unittest.TestCase):
    def test_spoken_form_preserves_label_and_gap(self):
        vocab = {"<blank>": 0, "a": 1, "b": 2}
        logits = np.eye(3, dtype=np.float32)[[0, 1, 0, 0, 0, 2, 0]] * 10
        tokens = match("1{a} b", logits, vocab)
        self.assertEqual([w["text"] for w in tokens], ["1", "b"])
        self.assertEqual([w["start"] for w in tokens], [.02, .10])
        with self.assertRaises(ValueError):
            match("1 b", logits, vocab)

    def test_grouping_and_manual_edits(self):
        tokens = [word("Har", .12, .25), word("word", .40, .56), word("voice", 1.0, 1.2)]
        rows = captions(tokens, 4, 2)
        self.assertEqual([r["words"] for r in rows], [["Har", "word"], ["voice"]])
        self.assertEqual(len(captions(tokens, 1, 2)), 3)
        row = rows[0]
        self.assertEqual(reveal_starts(row, {}), [.1])
        self.assertEqual(reveal_starts(row, {"progressive": True}), [.1, .4])
        row["start"] = .45
        self.assertEqual(reveal_starts(row, {"progressive": True}), [.45, .45])
        self.assertEqual(tokens[1]["start"], .4)

    def test_srt_and_overlap_validation(self):
        row = dict(words=["Roman", "Urdu"], focus=1, start=0, end=2)
        settings = dict(progressive=True, accent="#abcdef", scale=100, pos=65)
        self.assertEqual(reveal_starts(row, settings), [0])
        with self.assertRaises(ValueError):
            validate([row, row], settings, 4)

    def test_final_reveal_matches_full_caption(self):
        row = dict(words=["Har", "word,", "voice", "ke", "saath."], focus=2,
                   start=0, end=2, demoStarts=[0, .3, .6, .9, 1.2])
        for style in PRESETS:
            with self.subTest(style=style):
                settings = dict(progressive=True, style=style, scale=100, pos=65, accent="#ffdf8b")
                strip = preview_sprite(row, 180, 320, settings)
                self.assertEqual(strip.size, (180, 1600))
                final = strip.crop((0, 1280, 180, 1600))
                self.assertEqual(final.tobytes(), sprite(row, 180, 320, settings).tobytes())
