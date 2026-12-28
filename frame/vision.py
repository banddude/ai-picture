"""Turn a transient snapshot into pigments and a fixed set of storybook motifs."""
from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess

import numpy as np

from .protect import SUBJECTS

MODEL_SHA = "c5c2d13e59ae883e6af3b45daea64af4833a4951c92d116ec270d9ddbe998063"

# Generic presence only. Never infer identity, age, appearance or location.
OBJECTS = {
    0: "person", 2: "vehicle", 8: "sails", 14: "bird", 15: "cat",
    16: "dog", 25: "clouds", 32: "sun", 33: "bird",
    36: "skateboard", 37: "sails", 41: "sails", 58: "trees", 73: "books",
    74: "moon", 75: "flowers", 77: "castle",
}


def objects(predictions):
    if predictions.ndim != 3 or predictions.shape[0] != 1 or predictions.shape[2] != 85:
        raise ValueError("Unexpected detector format")
    # No box coordinates, counts or tracks are needed.
    scores = predictions[0, :, 4:5] * predictions[0, :, 5:]
    best = scores.argmax(axis=1)
    found = {}
    for i in np.flatnonzero(scores.max(axis=1) >= .42):
        category = best[i]
        motif = OBJECTS.get(category)
        if motif:
            found[motif] = max(found.get(motif, 0), float(scores[i, category]))
    return sorted(found, key=found.get, reverse=True)[:5]


def pigments(rgb):
    import cv2
    tiny = cv2.resize(rgb, (64, 36), interpolation=cv2.INTER_AREA).astype(int).reshape(-1, 3)
    # Weighted color swatches from broad hues. Never keep any spatial information.
    colors = tiny[(tiny.max(axis=1) > 50) & (tiny.min(axis=1) < 220)]
    if not len(colors):
        return []
    code = (colors // 48) @ np.array([36, 6, 1])
    groups = []
    for key, count in enumerate(np.bincount(code)):
        if count < 15:
            continue
        swatch = np.mean(colors[code == key], axis=0).astype(int)
        groups.append((count**.5 * (15 + np.ptp(swatch)), tuple(swatch)))
    return ["#%02x%02x%02x" % c for _, c in sorted(groups, reverse=True)[:4]]


def analyze(raw, model):
    import cv2
    cv2.setNumThreads(2)
    weights = Path(model)
    if sha256(weights.read_bytes()).hexdigest() != MODEL_SHA:
        raise ValueError("Unexpected vision weights")
    image = cv2.imdecode(np.frombuffer(raw, dtype=np.uint8), cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError("Invalid snapshot")
    rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    h, w = rgb.shape[:2]
    scale = 640 / max(h, w)
    x, y = max(1, int(w*scale)), max(1, int(h*scale))
    square = np.full((640, 640, 3), 114, np.uint8)
    square[:y, :x] = cv2.resize(rgb, (x, y))
    detector = cv2.dnn.readNetFromONNX(str(weights))
    detector.setInput(cv2.dnn.blobFromImage(square))
    return pigments(rgb), objects(detector.forward())


def _request(cfg, since, *options):
    env = os.environ.copy()
    if cfg.get("aiva_home"):
        env["FRAME_AIVA_HOME"] = str(Path(cfg["aiva_home"]).expanduser())
    if cfg.get("local_self_signed") is True:
        env["FRAME_LOCAL_SELF_SIGNED"] = "1"
    return subprocess.run([str(Path(cfg["protect_python"]).expanduser()),
                           str(Path(__file__).with_name("protect.py")), cfg["camera"], str(since),
                           *options],
                          stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                          timeout=55, env=env, check=False)


def activity(cfg, since=0):
    """Ask the local helper for camera activity only, never a snapshot."""
    if not cfg.get("camera"):
        return "disabled", []
    try:
        p = _request(cfg, since, "--events")
        if p.returncode:
            return ("private-or-offline" if p.returncode == 3 else "unavailable"), []
        status, subjects = json.loads(p.stdout)
        if status in ("motion", "quiet", "unavailable"):
            return status, []
        if status == "smart" and isinstance(subjects, list) and subjects:
            if all(s in SUBJECTS for s in subjects):
                return status, list(dict.fromkeys(subjects))
    except Exception:
        pass
    return "unavailable", []


def merge_motifs(native, observed):
    """Retain a brief detection, preferring a more specific visible animal."""
    subjects = list(dict.fromkeys([*native, *observed]))
    if "animal" in subjects:
        for species in ("dog", "cat", "bird"):
            if species in subjects:
                subjects.remove(species)
                subjects[subjects.index("animal")] = species
                break
    return subjects


def sample(cfg, model, since=0):
    if not cfg.get("camera"):
        return "disabled", [], []
    try:
        p = _request(cfg, since)
        if p.returncode:
            return {3: "private-or-offline", 4: "quiet"}.get(p.returncode, "unavailable"), [], []
        colors, motifs = analyze(p.stdout, model)
        return "local", colors, motifs
    except Exception:
        # A decoding or inference failure should not expose a snapshot or stop the art.
        return "unavailable", [], []


def reference(cfg):
    """Return one live JPEG in memory for image conditioning, without class mappings."""
    if not cfg.get("camera"):
        return "disabled", None
    try:
        result = _request(cfg, 0)
        if result.returncode == 3:
            return "private-or-offline", None
        if (not result.returncode and len(result.stdout) <= 8_000_000
                and result.stdout.startswith(b"\xff\xd8")):
            return "local", result.stdout
    except (OSError, ValueError, KeyError, subprocess.SubprocessError):
        pass
    return "unavailable", None
