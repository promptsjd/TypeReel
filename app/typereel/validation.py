"""Check dimensions, style bounds and non-overlapping caption times."""

import re


def check(data):
    d = float(data["duration"])
    w = int(data["width"])
    h = int(data["height"])
    if not (0 < d <= 600 and 80 <= w <= 4096 and 80 <= h <= 4096):
        raise ValueError("Use a clip up to 10 minutes and 4096 pixels per side.")
    k = min(1, 1920 / max(w, h), 1080 / min(w, h))
    return d, 2 * round(w * k / 2), 2 * round(h * k / 2)


def validate(rows, settings, d):
    if not (
        1 <= len(rows) <= 400
        and re.fullmatch("#[a-fA-F0-9]{6}", settings["accent"])
        and 60 <= settings["scale"] <= 140
        and 10 <= settings["pos"] <= 90
    ):
        raise ValueError("Check the caption settings.")
    t = 0
    for i, row in enumerate(rows):
        if not (
            0 <= row["focus"] < len(row["words"]) <= 12
            and all(isinstance(s, str) and len(s) <= 100 for s in row["words"])
        ):
            raise ValueError("Check the words in caption " + str(i + 1))
        if not (t <= row["start"] < row["end"] <= d + 0.002 and row["end"] - row["start"] >= 0.033):
            raise ValueError(
                "Check start and end times near caption "
                + str(i + 1)
                + ". Captions cannot overlap."
            )
        t = row["end"]
