"""One pass of a scheduled local painting. No background listener or HTTP server."""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime
import fcntl
import hashlib
from io import BytesIO
import json
import os
from pathlib import Path
import secrets
import tempfile
import time
from zoneinfo import ZoneInfo

from PIL import Image

from .painting import render
from .samsung import FrameTV, FrameError
from .city import conditions
from .studio import generate
from .vision import activity, merge_motifs, reference, sample


def atomic(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        try:
            tmp.write(data)
            tmp.flush()
            os.fsync(tmp.fileno())
            os.replace(tmp.name, path)
        finally:
            Path(tmp.name).unlink(missing_ok=True)


def save(path, value):
    atomic(path, (json.dumps(value, sort_keys=True) + "\n").encode())


def load(path):
    return json.loads(path.read_text())


def art_allowed(cfg):
    if cfg.get("clock_settings"):
        try:
            return load(Path(cfg["clock_settings"]).expanduser())["mode"] == "art"
        except (OSError, ValueError, KeyError, TypeError):
            return False
    return True


@contextmanager
def exclusive(path):
    with path.open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            yield False
        else:
            yield True


def echo(previous, pigments):
    """Mix a little of the last print into the next one."""
    if not previous or not pigments:
        return pigments or previous
    out = []
    for i, color in enumerate(pigments):
        old = bytes.fromhex(previous[i % len(previous)][1:])
        new = bytes.fromhex(color[1:])
        out.append("#" + bytes((2*a + 3*b)//5 for a, b in zip(old, new)).hex())
    return out


def composition(now, previous, observed, pigments, seed_offset=0):
    day = now.date().toordinal() + seed_offset
    same_day = previous.get("seed") == day
    hour = now.hour + now.minute/60
    remembered = previous.get("objects", []) if same_day else []
    # Carry a motif into one subsequent print; the palette fades more slowly.
    motifs = ["sails", "bird", "flowers"] if 6 <= hour < 20 else ["moon", "trees"]
    if 16 <= hour < 20:
        motifs.append("clouds")
    motifs.extend(observed)
    motifs.extend(remembered[:2])
    return {"palette": echo(previous.get("palette", []), pigments),
            "motifs": list(dict.fromkeys(motifs)), "seed": day, "hour": hour,
            "objects": observed}


class Exhibition:
    def __init__(self, home, tv=None):
        self.home = Path(home)
        self.config = self.home / "config.json"
        self.cfg = load(self.config)
        self.paused = self.home / "paused"
        self.record = self.home / "print.json"
        self.tv = tv or FrameTV(self.cfg["host"], self.home, port=self.cfg.get("port", 8002))

    def eligible(self):
        return (not self.paused.exists() and self.cfg == load(self.config)
                and art_allowed(self.cfg))

    def previous_image(self, previous, current):
        # Use only our last confirmed print. Never read another TV selection.
        if not previous or previous.get("current") != current:
            return None
        image = (self.home / "current.jpg").read_bytes()
        row = next((row for row in load(self.tv.ledger) if row["id"] == current), None)
        if not row or hashlib.sha256(image).hexdigest() != row["image"]:
            raise ValueError("Prior artwork verification failed")
        return image

    def pass_once(self, *, resume=False, refresh=False, now=None):
        if not self.eligible():
            return "paused"
        realtime = now is None
        now = now or datetime.now(ZoneInfo(self.cfg.get("timezone", "America/Los_Angeles")))
        previous = load(self.record) if self.record.exists() else {}
        interval = now.timestamp() - previous.get("displayed", 0)
        # Limit panel writes even if a room is busy. A timer can run more frequently.
        diffusion = self.cfg.get("renderer") == "sd-turbo"
        cooldown = 300 if diffusion else 900
        if not (resume or refresh) and previous and 0 <= interval < cooldown:
            return "resting"
        current = self.tv.current_id()
        if not current:
            return "standby"
        if not resume and previous and current != previous["current"]:
            return "other-art"
        if not self.eligible():
            return "paused"
        # The first pass and a change of hour refresh even in a quiet room.
        slot = now.strftime("%Y%m%d%H%z")
        periodic = slot != previous.get("slot") or resume or refresh
        since = previous.get("sampled", previous.get("displayed", 0))
        event, native = activity(self.cfg, since)
        if not periodic:
            if event not in ("smart", "motion"):
                return event
            if event == "motion" and 0 <= interval < 600:
                return "resting"
        if not self.eligible():
            return "paused"
        reason = ("manual" if refresh or resume else "hour" if periodic else event)
        if diffusion:
            # Protect events determine WHEN. The images supply the subject.
            prior = self.previous_image(previous, current)
            source, still = reference(self.cfg)
            if source == "private-or-offline" and not periodic:
                return source
            if not prior and not still:
                return "no-reference"
            inputs = {"seed": secrets.randbelow(2**31 - 1) + 1,
                      "prior": prior, "still": still,
                      "local_time": now.strftime("%B %d, %Y %I:%M %p %Z"),
                      "conditions": conditions(self.home, now)}
            if not self.eligible():
                return "paused"
            jpeg, spec = generate(self.home, inputs, previous)
            del inputs, still, prior
        else:
            source, colors, observed = sample(self.cfg, self.home / "yolox.onnx", 0)
            if source == "private-or-offline":
                native = []
                if not periodic:
                    return source
            spec = composition(now, previous, merge_motifs(native, observed), colors)
            jpeg = render(spec["palette"], spec["motifs"], spec["seed"], spec["hour"])
        with Image.open(BytesIO(jpeg)) as check:
            if check.size != (3840, 2160) or check.format != "JPEG":
                raise ValueError("Invalid painting")
            check.verify()
        if not self.eligible():
            return "paused"
        # Cooperate with the pre-existing clock's short mode-change lock.
        if self.cfg.get("clock_settings"):
            guard = Path(self.cfg["clock_settings"]).expanduser().with_name("presence-decision.lock")
        else:
            guard = self.home / "publishing.lock"
        with exclusive(guard) as ready:
            if not ready or not self.eligible():
                return "deferred"
            new_id = self.tv.publish(jpeg, expected_id=current)
            if not new_id:
                return "deferred"
            initial = previous.get("original", current)
            if resume and current != previous.get("current"):
                initial = current
            save(self.record, {**spec, "current": new_id, "original": initial,
                               "renderer": "sd-turbo" if diffusion else "reservoir",
                               "reason": reason, "source": source, "slot": slot,
                               "sampled": now.timestamp(),
                               "displayed": time.time() if realtime else now.timestamp()})
            atomic(self.home / "current.jpg", jpeg)
        return "displayed-" + source

    def run(self, command):
        if command in ("pause", "restore"):
            self.paused.touch(mode=0o600)
        with exclusive(self.home / "job.lock") as ready:
            if not ready:
                return "busy"
            if command == "pause":
                return "paused"
            if command == "restore":
                if not self.record.exists() or not art_allowed(self.cfg):
                    return "paused"
                row = load(self.record)
                return "restored" if self.tv.restore(row["original"], row["current"]) else "deferred"
            if command == "status":
                row = load(self.record) if self.record.exists() else {}
                cid = self.tv.current_id()
                return json.dumps({"enabled": self.eligible(), "art_mode": bool(cid),
                                   "selected": bool(cid and cid == row.get("current")),
                                   "renderer": row.get("renderer", "reservoir"),
                                   "mode": row.get("mode"), "parent": row.get("parent"),
                                   "weather_source": row.get("weather_source"),
                                   "last_reason": row.get("reason"),
                                   "last_source": row.get("source"), "last_update": row.get("displayed")})
            if command in ("camera-off", "camera-on"):
                if command == "camera-off":
                    if self.cfg.get("camera"):
                        self.cfg["paused_camera"] = self.cfg.pop("camera")
                elif self.cfg.get("paused_camera"):
                    self.cfg["camera"] = self.cfg.pop("paused_camera")
                save(self.config, self.cfg)
                return "camera-enabled" if self.cfg.get("camera") else "camera-disabled"
            if command == "resume":
                self.paused.unlink(missing_ok=True)
            return self.pass_once(resume=command == "resume", refresh=command == "refresh")


def execute(home, command):
    # Store only one status, never a timeline, stack trace or camera data.
    try:
        result = Exhibition(home).run(command)
    except FrameError as error:
        result = "TV error: " + str(error)
    except Exception as error:
        result = "error: " + type(error).__name__
    if command not in ("status",) and result != "busy":
        save(Path(home) / "status.json", {"result": result})
    return result
