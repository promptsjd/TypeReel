"""Application operations for one local editing session."""

import io
import json
import shutil
import secrets

from . import model
from .alignment import match
from .captions import captions
from .export import encode
from .media import audio
from .paths import DEMO, PRESET, HOME
from .rendering import preview_sprite
from .validation import check, validate
from .video_files import choose_video, stage_video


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
        self.work = work
        self.candidate = None
        self.preset = preset
        self.status = "Ready"
        self.logits = None
        self.candidate_mime = self.source_mime = "application/octet-stream"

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

    def project_preferences(self):
        try:
            data = json.loads((HOME / "my-project-state.json").read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except (OSError, ValueError):
            return {}

    def save_project_preferences(self, data):
        path = HOME / "my-project-state.json"
        temp = path.with_suffix(".tmp")
        temp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        temp.replace(path)
        return {}

    def new_candidate(self):
        if self.candidate:
            try:
                self.candidate.unlink(missing_ok=True)
            except OSError:
                pass
        self.candidate = self.work / ("video-" + secrets.token_hex(12))

    def select_video(self, data):
        path = choose_video()
        return {"path": path} if path else {"cancelled": True}

    def locate_video(self, data):
        self.report("Opening the video on this computer...")
        self.new_candidate()
        result = stage_video(data["path"], self.candidate, data.get("expected"))
        self.candidate_mime = result["mime"]
        return result

    def commit_video(self, data):
        if not self.candidate or not self.candidate.is_file():
            raise ValueError("Choose a video first.")
        previous = self.source
        self.source = self.candidate
        self.candidate = None
        try:
            previous.unlink(missing_ok=True)
        except OSError:
            pass
        self.source_mime = self.candidate_mime
        self.logits = None
        self.report("Ready")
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
