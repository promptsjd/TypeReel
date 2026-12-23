"""Group words, choose emphasis and schedule progressive reveals."""

import re

stop = set(
    "a an the i my to from of for have your this with you in and on it is was ka ke ki ko hai hain ho hoon ne bhi ek aik aur phir toh to se ye yeh woh wo mein main mai par pe tu tak ab abhi kar raha rahi rahe tha thi hu k liye yahan meri mera mere jis jo jab lekin".split()
)


def clean(w):
    return re.sub("[^a-z0-9]", "", w.lower())


def focus(ws):
    def score(i):
        s = clean(ws[i])
        return (
            -100
            if not s or s in stop
            else min(len(s), 10) + 3 * any(c.isdigit() for c in s) + int(ws[i].isupper()) * 2
        )

    return max(range(len(ws)), key=score)


def captions(words, limit, duration):
    rows = []
    tmp = []
    for i, w in enumerate(words):
        tmp.append(w)
        gap = words[i + 1]["start"] - w["end"] if i + 1 < len(words) else 999
        if (
            len(tmp) >= limit
            or gap >= 0.29
            or w["lineEnd"]
            or re.search(r"[.?!…]$|[,;:]$", w["text"])
        ):
            labels = [m["text"] for m in tmp]
            start = round(max(0, tmp[0]["start"] - 0.02), 3)
            end = round(min(duration, w["end"] + min(0.08, max(0, gap - 0.02))), 3)
            if rows:
                rows[-1]["end"] = min(start, rows[-1]["end"])
            rows.append(
                dict(
                    words=labels,
                    start=start,
                    end=end,
                    focus=focus(labels),
                    tokens=tmp,
                    review=any(
                        m["score"] < -4.5 or m["evidence"] < 0.25 or m["end"] - m["start"] > 1.4
                        for m in tmp
                    ),
                )
            )
            tmp = []
    if len(rows) > 400:
        raise ValueError("More than 400 captions. Use more words per line or a shorter Reel.")
    for i, row in enumerate(rows):
        if row["end"] - row["start"] < 0.04:
            end = rows[i + 1]["start"] if i + 1 < len(rows) else duration
            row["end"] = round(min(end, row["start"] + 0.05), 3)
            row["review"] = True
    return rows


def reveal_starts(row, settings):
    # The first word follows the existing cue boundary, including hand edits.
    # Later words use the original absolute onsets, even across a pause.
    start = row["start"]
    if not settings.get("progressive") or len(row["words"]) == 1:
        return [start]
    times = [t["start"] for t in row.get("tokens", [])] or row.get("demoStarts", [])
    if len(times) != len(row["words"]):
        return [start]  # Imported SRT has cue timing only.
    last = max(start, row["end"] - 1 / 30)
    return [start] + [max(start, min(last, t)) for t in times[1:]]
