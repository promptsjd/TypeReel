"""Render transparent caption artwork independently of encoding."""

from PIL import Image, ImageDraw, ImageFilter

from .captions import reveal_starts
from .typography import PRESETS, font


def _layout(draw, row, width, unit, settings, shown):
    # Reserve the full layout, even for lines with no visible words yet.
    words, focus = row["words"], row["focus"]
    preset = PRESETS[settings["style"]]
    white = "#fffdf6"
    sections = (
        (0, focus, preset.before, white),
        (focus, focus + 1, preset.emphasis, settings["accent"]),
        (focus + 1, len(words), preset.after, white),
    )
    for start, end, (family, factor), color in sections:
        text = preset.transform(" ".join(words[start:end]))
        if not text:
            continue
        size = max(2, round(unit * factor))
        bounds = draw.textbbox((0, 0), text, font=font(family, size))
        shrink = min(1, 0.824 * width / max(1, bounds[2] - bounds[0]))
        face = font(family, max(2, int(size * shrink)))
        box = draw.textbbox((0, 0), text, font=face)
        if shown is not None and shown < end:
            text = preset.transform(" ".join(words[start:shown])) if shown > start else ""
        yield text, face, box, color


def _shadow(canvas, unit):
    w, h = canvas.size
    alpha = canvas.getchannel("A")
    back = Image.new("RGBA", (w, h))
    for r, k in [(0.017, 2.45), (0.004, 1.5)]:
        mask = alpha.filter(ImageFilter.GaussianBlur(unit * r)).point(
            lambda v: min(255, int(k * v))
        )
        sh = Image.new("RGBA", (w, h), (9, 8, 12, 0))
        sh.putalpha(mask)
        back.alpha_composite(sh, (0, int(unit * 0.006)))
    back.alpha_composite(canvas)
    return back


def sprite(row, w, h, settings, shown=None):
    canvas = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(canvas)
    unit = min(w, h * 0.72) * settings["scale"] / 100
    lines = list(_layout(d, row, w, unit, settings, shown))
    gap = round(unit * 0.025)
    total = sum(b[3] - b[1] for _, _, b, _ in lines) + gap * (len(lines) - 1)
    top = int(max(h * 0.06, min(h * 0.93 - total, h * settings["pos"] / 100 - total / 2)))
    for txt, ft, b, col in lines:
        left = int((w - b[0] - b[2]) / 2)
        if txt:
            d.text(
                (left, top - b[1]),
                txt,
                font=ft,
                fill=col,
                stroke_width=max(1, round(unit * 0.002)),
                stroke_fill=(10, 10, 14, 155),
            )
        top += b[3] - b[1] + gap
    return _shadow(canvas, unit)


def preview_sprite(row, w, h, settings):
    # One PNG per cue lets playback and scrubbing switch words locally.
    n = len(reveal_starts(row, settings))
    if n == 1:
        return sprite(row, w, h, settings)
    strip = Image.new("RGBA", (w, n * h))
    for j in range(n):
        strip.paste(sprite(row, w, h, settings, j + 1), (0, j * h))
    return strip
