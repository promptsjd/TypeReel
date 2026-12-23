"""Keep resources independent of the working directory."""

from pathlib import Path

HOME = Path(__file__).resolve().parents[1]
WEB = HOME / "web"
MODEL = HOME.parent / "runtime" / "speech.onnx"
DEMO = HOME / "demo.mp4"
PRESET = HOME / "my-style.json"
