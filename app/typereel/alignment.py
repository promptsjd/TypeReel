"""Match transcript letters to speech and recover each word timestamp."""

import re
import unicodedata

import numpy as np


def ctc(logits, ids, blank):
    # Viterbi path through interleaved CTC blank and letter states.
    states = np.full(len(ids) * 2 + 1, blank, dtype=int)
    states[1::2] = ids
    prev = np.full(len(states), -np.inf)
    prev[0] = 0
    trace = np.zeros((len(logits), len(states)), np.uint8)
    skip = np.zeros(len(states), bool)
    skip[2:] = (states[2:] != blank) & (states[2:] != states[:-2])
    for k, logit in enumerate(logits):
        one = np.roll(prev, 1)
        one[0] = -np.inf
        two = np.where(skip, np.roll(prev, 2), -np.inf)
        trace[k] = np.argmax(np.stack((prev, one, two)), axis=0)
        prev = np.maximum(np.maximum(prev, one), two) + logit[states]
    j = len(states) - 2 + int(prev[-1] > prev[-2])
    if not np.isfinite(prev[j]):
        raise ValueError("Too many letters for this audio.")
    first = np.zeros(len(ids), int)
    last = np.zeros(len(ids), int)
    for k in reversed(range(len(logits))):
        if j % 2:
            first[j // 2] = k
            last[j // 2] = max(last[j // 2], k + 1)
        j -= int(trace[k, j])
    return first, last


def plain(w):
    return "".join(c for c in unicodedata.normalize("NFKD", w).lower() if "a" <= c <= "z")


def match(text, logits, vocabulary):
    # Keep exact display spelling and allow a separate spoken form inside braces.
    ids = []
    segments = []
    words = []
    for line in text.strip().splitlines():
        for token in re.findall(r"[^\s{}]+(?:\{[^{}]*\})?", line):
            label, marker, spoken = token.partition("{")
            if not marker and any(c.isdigit() for c in label):
                raise ValueError(
                    "Spell numbers as spoken or give a reading, for example 48{forty eight} or 48{artalees}."
                )
            normalized = plain(spoken if marker else label)
            if not normalized:
                if any(c.isalnum() for c in token):
                    raise ValueError("Use Roman Urdu or English script.")
                if words:
                    words[-1]["text"] += " " + label
                continue
            if len(label) > 100:
                raise ValueError("Check for a missing space near " + label[:20])
            a = len(ids)
            ids.extend(vocabulary[c] for c in normalized)
            words.append(dict(text=label, lineEnd=False))
            segments.append((a, len(ids)))
        if words:
            words[-1]["lineEnd"] = True
    if not ids:
        raise ValueError("Enter the words you spoke in Roman Urdu or English.")
    if len(ids) > len(logits) or len(ids) > 12000:
        raise ValueError("The transcript is too long for the recording.")
    if len(ids) * len(logits) > 98000000:
        raise ValueError("Split this long clip to limit memory use.")
    first, last = ctc(logits, ids, vocabulary["<blank>"])
    scores = logits - logits.max(axis=1, keepdims=True)
    scores -= np.log(np.exp(scores).sum(axis=1, keepdims=True))
    conf = np.array([np.max(scores[a:b, j]) for a, b, j in zip(first, last, ids)])
    for w, (a, b) in zip(words, segments):
        w["start"] = round(float(first[a]) * 0.02, 3)
        w["end"] = round(float(last[b - 1]) * 0.02, 3)
        w["score"] = round(float(np.mean(conf[a:b])), 3)
        w["evidence"] = round(float(np.mean(conf[a:b] > -2.5)), 3)
    return words
