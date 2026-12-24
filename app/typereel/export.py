"""Build a transparent timeline and encode the MP4."""

import math
import subprocess

from PIL import Image

from .captions import reveal_starts
from .media import FF, FLAGS
from .rendering import sprite


def _write_timeline(folder, rows, duration, w, h, settings, report):
    # Each transparent PNG lasts until its next boundary. No frame-by-frame Python loop.
    track = {0: "blank.png"}
    Image.new("RGBA", (w, h)).save(folder / "blank.png")
    for i, row in enumerate(rows):
        report("Setting type   " + str(i + 1) + " / " + str(len(rows)))
        starts = reveal_starts(row, settings)
        # If several words land in one video tick, show the entire prefix.
        steps = {round(t * 30): j for j, t in enumerate(starts, 1)}
        for tick, j in steps.items():
            name = f"cue{i}_{j}.png" if len(starts) > 1 else f"cue{i}.png"
            sprite(row, w, h, settings, j if len(starts) > 1 else None).save(
                folder / name, compress_level=2
            )
            track[tick] = name
        track[round(row["end"] * 30)] = "blank.png"
    points = sorted(track)
    end = math.ceil(duration * 30) + 30
    with (folder / "list.txt").open("w", encoding="ascii") as f:
        for a, b in zip(points, points[1:] + [end]):
            f.write("file " + track[a] + "\noption framerate 30\nduration %.7f\n" % ((b - a) / 30))
        f.write("file blank.png\noption framerate 30\n")


def _command(source, w, h, duration):
    return [
        FF,
        "-nostdin",
        "-loglevel",
        "error",
        "-y",
        "-i",
        str(source),
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        "list.txt",
        "-filter_complex_threads",
        "3",
        "-filter_complex",
        f"[0:v]scale={w}:{h},setsar=1[base];[1:v]format=rgba,fps=30[art];[base][art]overlay=0:0:eof_action=pass:format=yuv420,format=yuv420p[v]",
        "-map",
        "[v]",
        "-map",
        "0:a:0?",
        "-c:v",
        "libx264",
        "-crf",
        "18",
        "-preset",
        "veryfast",
        "-threads",
        "6",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-movflags",
        "+faststart",
        "-t",
        str(duration),
        "-progress",
        "pipe:1",
        "result.mp4",
    ]


def _alpha_command(source, duration, with_audio=False):
    cmd = [FF, "-nostdin", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0",
           "-i", "list.txt"]
    if with_audio:
        cmd += ["-i", str(source), "-map", "0:v:0", "-map", "1:a:0?", "-c:a", "aac", "-b:a", "192k"]
    else:
        cmd += ["-an"]
    return cmd + ["-vf", "format=argb,fps=30", "-c:v", "qtrle", "-t", str(duration),
                  "-progress", "pipe:1", "result.mov"]


def encode(source, folder, rows, duration, w, h, settings, report, alpha=False, with_audio=False):
    _write_timeline(folder, rows, duration, w, h, settings, report)
    cmd = _alpha_command(source, duration, with_audio) if alpha else _command(source, w, h, duration)
    with (folder / "error.log").open("wb") as err:
        p = subprocess.Popen(
            cmd, cwd=folder, stdout=subprocess.PIPE, stderr=err, creationflags=FLAGS
        )
        for line in p.stdout:
            if line.startswith(b"out_time_us=") and line[12:].strip().isdigit():
                report(
                    "Encoding MP4   " + str(min(99, int(float(line[12:]) / duration / 1e4))) + "%"
                )
        p.stdout.close()
        if p.wait():
            raise ValueError(
                (folder / "error.log").read_text(errors="replace")[-400:]
                or "Encoding failed. Check free disk space."
            )
    return folder / ("result.mov" if alpha else "result.mp4")
