from datetime import datetime, timedelta, timezone
from io import BytesIO
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import numpy as np
from PIL import Image

from frame.protect import select
from frame.service import Exhibition, composition, load, save
from frame.vision import objects, sample

NOW = datetime(2026, 12, 1, 9, 11, tzinfo=timezone.utc)


def image():
    b = BytesIO()
    Image.new("RGB", (3840, 2160), "blue").save(b, "JPEG")
    return b.getvalue()


class LocalVisionTest(unittest.TestCase):
    def test_exact_unique_name_and_privacy(self):
        target = SimpleNamespace(name="Living Room", is_privacy_on=False, is_connected=True)
        self.assertIs(select([target], "living room"), target)
        self.assertIsNone(select([target], "living"))
        self.assertIsNone(select([target, target], "living room"))
        target.is_privacy_on = True
        self.assertIsNone(select([target], "living room"))
        target.is_privacy_on, target.is_connected = False, False
        self.assertIsNone(select([target], "living room"))

    def test_generic_person_and_no_duplicate_motifs(self):
        predictions = np.zeros((1, 6, 85))
        for row, cls in enumerate([0, 16, 16, 36, 76, 73]):
            predictions[0, row, 4] = 1
            predictions[0, row, 5+cls] = .9 if row < 5 else .2
        self.assertEqual(objects(predictions), ["person", "dog", "skateboard"])

    def test_subprocess_failure_does_not_leak_output(self):
        cfg = {"camera": "test", "protect_python": "python"}
        with patch("frame.vision.subprocess.run", return_value=SimpleNamespace(
                stdout=b"private", returncode=5)):
            self.assertEqual(sample(cfg, "model"), ("unavailable", [], []))
        self.assertEqual(sample({}, None), ("disabled", [], []))

    def test_palette_echo_and_motif_decay(self):
        first = composition(NOW, {}, ["dog"], ["#000000"])
        second = composition(NOW, first, [], ["#ffffff"])
        self.assertIn("dog", second["motifs"])
        self.assertEqual(second["palette"], ["#999999"])
        self.assertNotIn("dog", composition(NOW, second, [], [])["motifs"])


class ServiceTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.mode = self.home/"mode.json"
        save(self.mode, {"mode": "art"})
        save(self.home/"config.json", {"camera":"test", "clock_settings": str(self.mode)})
        self.tv = Mock()
        self.tv.current_id.return_value = "first"
        self.tv.publish.return_value = "new"
        self.app = Exhibition(self.home, tv=self.tv)
        self.activity = self.patched("frame.service.activity", ("quiet", []))
        self.read = self.patched("frame.service.sample", ("local", ["#999999"], ["dog"]))
        self.render = self.patched("frame.service.render", image())

    def patched(self, what, result):
        p = patch(what, return_value=result)
        self.addCleanup(p.stop)
        return p.start()

    def test_full_cycle_and_throttle(self):
        self.assertEqual(self.app.pass_once(now=NOW), "displayed-local")
        self.tv.publish.assert_called_once_with(self.render.return_value, expected_id="first")
        self.assertEqual(load(self.app.record)["original"], "first")
        self.assertEqual(self.app.pass_once(now=NOW+timedelta(minutes=13)), "resting")
        self.assertEqual(self.read.call_count, 1)
        self.assertEqual(set(p.name for p in self.home.iterdir()),
                         {"publishing.lock" if not self.app.cfg.get("clock_settings") else "presence-decision.lock",
                          "print.json","current.jpg","config.json","mode.json"})
        self.tv.current_id.return_value = "new"
        self.read.return_value = ("quiet", [], [])
        self.assertEqual(self.app.pass_once(now=NOW+timedelta(minutes=22)), "quiet")
        self.assertEqual(self.app.pass_once(now=NOW+timedelta(hours=1)), "displayed-quiet")

    def test_standby_or_clock_does_not_sample(self):
        self.tv.current_id.return_value = None
        self.assertEqual(self.app.pass_once(), "standby")
        self.tv.current_id.return_value = "first"
        for mode in ("clock","auto"):
            save(self.mode, {"mode": mode})
            self.assertEqual(self.app.pass_once(), "paused")
        self.mode.unlink()
        self.assertEqual(self.app.pass_once(), "paused")
        self.read.assert_not_called()

    def test_other_selection_wins(self):
        self.app.pass_once(now=NOW)
        self.tv.current_id.return_value = "other"
        self.assertEqual(self.app.pass_once(now=NOW+timedelta(hours=2)), "other-art")
        self.assertEqual(self.read.call_count, 1)

    def test_manual_change_while_rendering(self):
        def change(*args):
            save(self.mode, {"mode":"clock"})
            return image()
        self.render.side_effect = change
        self.assertEqual(self.app.pass_once(), "paused")
        self.tv.publish.assert_not_called()

    def test_unconfirmed_publish_never_advances(self):
        self.tv.publish.return_value = None
        self.assertEqual(self.app.pass_once(), "deferred")
        self.assertFalse(self.app.record.exists())

    def test_pause_and_restore(self):
        self.app.pass_once(now=NOW)
        self.assertEqual(self.app.run("restore"), "restored")
        self.tv.restore.assert_called_once_with("first", "new")
        self.assertEqual(self.app.pass_once(), "paused")
        self.assertEqual(self.app.run("resume"), "displayed-local")
        self.assertFalse(self.app.paused.exists())

    def test_camera_toggle(self):
        self.assertEqual(self.app.run("camera-off"), "camera-disabled")
        self.assertNotIn("camera", load(self.app.config))
        self.assertEqual(self.app.run("camera-on"), "camera-enabled")
        self.assertEqual(load(self.app.config)["camera"], "test")


if __name__ == "__main__":
    unittest.main()
