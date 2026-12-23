"""CPU speech inference with overlapping windows."""

import json
import math
import os
from functools import lru_cache

import numpy as np
import onnxruntime as ort

from .paths import HOME, MODEL

VOC = json.loads((HOME / "vocab.json").read_text())


@lru_cache(1)
def load():
    op = ort.SessionOptions()
    op.intra_op_num_threads = min(6, os.cpu_count() or 2)
    op.inter_op_num_threads = 1
    op.enable_cpu_mem_arena = False
    op.add_session_config_entry("session.intra_op.allow_spinning", "0")
    return ort.InferenceSession(str(MODEL), sess_options=op, providers=["CPUExecutionProvider"])


def emissions(samples, report):
    if len(samples) < 4800 or not np.isfinite(samples).all() or np.max(np.abs(samples)) < 0.0001:
        raise ValueError("No usable voice track. Check your video audio.")
    report("Loading the speech model")
    session = load()
    # Use two seconds of overlapping context at window boundaries.
    step = 16 * 16000
    out = []
    for pos in range(0, len(samples), step):
        report(
            "Analyzing speech   "
            + str(pos // 16000)
            + " / "
            + str(math.ceil(len(samples) / 16000))
            + " s"
        )
        lo = max(0, pos - 32000)
        hi = min(len(samples), pos + step + 32000)
        wave = np.pad(samples[lo:hi].astype("f"), (0, 400))
        inp = {}
        for f in session.get_inputs():
            if "mask" in f.name:
                inp[f.name] = np.ones((1, len(wave)), np.int64 if "int64" in f.type else np.int32)
            else:
                inp[f.name] = wave[None, :]
        y = session.run(None, inp)[0][0]
        offset = (pos - lo) // 320
        out.append(
            y[offset : offset + min(step // 320, math.ceil((len(samples) - pos) / 320))].copy()
        )
    logits = np.concatenate(out).astype(np.float32)
    if not np.isfinite(logits).all() or logits.shape[1] != len(VOC):
        raise ValueError("Speech model produced invalid data.")
    return logits
