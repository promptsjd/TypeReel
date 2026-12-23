"""Read mono samples using the bundled FFmpeg executable."""

import os
import shutil
import subprocess

import numpy as np

try:
    import imageio_ffmpeg

    FF = imageio_ffmpeg.get_ffmpeg_exe()
except ImportError:
    FF = shutil.which("ffmpeg")
FLAGS = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def run(args):
    p = subprocess.run(
        [FF, "-nostdin", "-loglevel", "error", *map(str, args)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        creationflags=FLAGS,
    )
    if p.returncode:
        raise ValueError(p.stderr.decode(errors="replace")[-500:] or "Could not read video")
    return p.stdout


def audio(path):
    return np.frombuffer(
        run(
            [
                "-i",
                path,
                "-vn",
                "-af",
                "aresample=async=1:first_pts=0",
                "-t",
                "602",
                "-ac",
                "1",
                "-ar",
                "16000",
                "-f",
                "f32le",
                "-",
            ]
        ),
        dtype="<f4",
    )
