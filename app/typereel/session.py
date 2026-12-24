"""Application operations for one local editing session."""

import io
import json
import shutil

from . import model
from .alignment import match
from .captions import captions
from .export import encode
from .media import audio
from .paths import DEMO, PRESET
from .rendering import preview_sprite
from .validation import check, validate


def preview(data):
    duration, width, height = check(data)
    row, settings = data["row"], data["settings"]
    validate([row], settings, duration)
    scale = min(1, 660 / max(width, height))
    image = preview_sprite(row, round(width * scale), round(height * scale), settings)
    buf = io.BytesIO()
    image.save(buf, format="PNG", compress_level=2)
    return buf.getvalue()


class Session:
    def __init__(self, work, preset=PRESET):
        self.source = work / "source"
        self.render = work / "render"
        self.preset = preset
        self.status = "Ready"
        self.logits = None

    def report(self, message):
        self.status = message
        print(message, flush=True)

    def read_style(self):
        try:
            return json.loads(self.preset.read_text())
        except (OSError, ValueError):
            return {}

    def save_style(self, settings):
        validate([dict(words=["style"], focus=0, start=0, end=1)], settings, 1)
        self.preset.write_text(json.dumps(settings))
        return {}

    def upload(self, stream, size):
        if not 0 < size <= 4 * 1024**3:
            raise ValueError("Choose a file below 4 GB.")
        self.logits = None
        self.report("Opening the video on this computer...")
        with self.source.open("wb") as target:
            while size > 0:
                chunk = stream.read(min(size, 1024**2))
                if not chunk:
                    raise ValueError("File transfer interrupted.")
                target.write(chunk)
                size -= len(chunk)
        return {}

    def sync(self, data):
        duration, _, _ = check(data)
        if data.get("demo"):
            raise ValueError("The demo is silent. Choose a video with your own voice first.")
        if not data["script"].strip():
            raise ValueError("Paste your script.")
        # Cache only acoustic output. Revisions to the script can reuse it.
        if self.logits is None:
            self.report("Reading audio on your computer...")
            try:
                samples = audio(self.source)
            except Exception as error:
                raise ValueError(
                    "No readable audio. Use the video with your spoken audio."
                ) from error
            self.logits = model.emissions(samples, self.report)
        self.report("Aligning the words to the audio...")
        words = match(data["script"], self.logits, model.VOC)
        if len(words) > 3 and sum(w["evidence"] < 0.25 for w in words) / len(words) > 0.58:
            raise ValueError(
                "Weak audio match. Check the script against the recording. No timings were guessed."
            )
        rows = captions(words, max(1, min(8, int(data["limit"]))), duration)
        for row in rows:
            if row["end"] - row["start"] < 0.033:
                label = " ".join(row["words"])
                raise ValueError(
                    f'Too little audio matched near "{label}". Check the words or combine more words per caption.'
                )
        self.report("Ready")
        return rows

    def export(self, data):
        duration, width, height = check(data)
        source = DEMO if data.get("demo") else self.source
        rows, settings = data["rows"], data["settings"]
        validate(rows, settings, duration)
        shutil.rmtree(self.render, ignore_errors=True)
        self.render.mkdir(exist_ok=True)
        encode(source, self.render, rows, duration, width, height, settings, self.report,
               alpha=data.get("format") in ("alpha", "alpha_audio"),
               with_audio=data.get("format") == "alpha_audio")
        self.report("Ready")
        return {}
