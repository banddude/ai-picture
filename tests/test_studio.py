from datetime import timedelta
from io import BytesIO
from unittest.mock import patch
import unittest

from PIL import Image

from frame.service import load, save
from frame.studio import direction, generate, check_composition
import test_service as base
from test_service import NOW, image


class LiveStudio(unittest.TestCase):
    patched = base.ServiceTest.patched

    def setUp(self):
        base.ServiceTest.setUp(self)
        self.app.cfg["renderer"] = "sd-turbo"
        save(self.app.config, self.app.cfg)
        self.draw = self.patched("frame.service.generate", (image(), {"place": 1, "style": 2, "lead": 3}))
        self.assertEqual(self.app.pass_once(now=NOW), "displayed-local")
        self.tv.current_id.return_value = "new"

    def at(self, minutes, **opts):
        return self.app.pass_once(now=NOW+timedelta(minutes=minutes), **opts)

    def test_smart_event_survives_cooldown_and_empty_snapshot(self):
        self.activity.return_value = "smart", ["animal"]
        self.read.return_value = "local", [], []
        self.assertEqual(self.at(4), "resting")
        self.assertEqual(self.activity.call_count, 1)
        self.assertEqual(self.at(5), "displayed-local")
        self.activity.assert_called_with(self.app.cfg, NOW.timestamp())
        self.assertEqual(self.draw.call_args.args[1]["objects"], ["animal"])
        state = load(self.app.record)
        self.assertEqual(state["reason"], "smart")
        self.assertEqual(state["renderer"], "sd-turbo")
        self.assertNotIn("objects", state)
        self.assertNotIn("animal", self.app.record.read_text())
        self.render.assert_not_called()

    def test_motion_does_not_replace_hourly_or_request_idle_stills(self):
        self.assertEqual(self.at(5), "quiet")
        self.activity.return_value = "motion", []
        self.assertEqual(self.at(9), "resting")
        self.assertEqual(self.read.call_count, 1)
        self.assertEqual(self.at(10), "displayed-local")
        self.assertEqual(load(self.app.record)["reason"], "motion")
        self.activity.return_value = "unavailable", []
        self.read.return_value = "unavailable", [], []
        self.assertEqual(self.at(49), "displayed-unavailable")
        self.assertEqual(load(self.app.record)["reason"], "hour")

    def test_refresh_respects_art_and_pause(self):
        self.tv.current_id.return_value = "user"
        self.assertEqual(self.at(1, refresh=True), "other-art")
        self.app.paused.touch()
        self.assertEqual(self.at(1, refresh=True), "paused")
        self.assertEqual(self.draw.call_count, 1)

    def test_failures_do_not_consume_events(self):
        row = load(self.app.record)
        self.draw.side_effect = ValueError("duplicate")
        with self.assertRaises(ValueError):
            self.at(60)
        self.assertEqual(load(self.app.record), row)
        self.assertEqual(self.tv.publish.call_count, 1)

    def test_different_scene_and_medium_and_camera_influence(self):
        spec = {"objects": ["person", "dog"], "seed": 41, "palette": ["#ff0000"], "hour": 10}
        text, indices = direction(spec, {})
        self.assertIn("Chihuahua", text)
        self.assertIn("vermilion", text)
        second, following = direction({**spec, "objects": ["person"]}, indices)
        self.assertIn("traveler", second)
        self.assertNotEqual(indices["style"], following["style"])
        self.assertNotEqual(indices["place"], following["place"])

    def test_reject_denoising_failure(self):
        # High contrast alone does not guarantee a coherent image.
        noisy = Image.new("L", (704, 384))
        noisy.putdata(bytes([0, 255]) * (704 * 384 // 2))
        with self.assertRaisesRegex(ValueError, "Noisy"):
            check_composition(noisy)

    def test_engine_contract_and_near_duplicate_rejection(self):
        spec = {"objects": [], "seed": 5, "palette": [], "hour": 20}
        im = Image.new("RGB", (704, 384), "black")
        im.paste("white", (352, 0, 704, 384))
        def fake(args, **kw):
            self.assertTrue(kw["timeout"] > 0)
            im.save(args[args.index("-o")+1])
        with patch("frame.studio.subprocess.run", side_effect=fake):
            jpeg, _ = generate(self.home, spec, {})
            with Image.open(BytesIO(jpeg)) as actual:
                self.assertEqual(actual.size, (3840, 2160))
                self.assertEqual(actual.format, "JPEG")
                self.assertFalse(actual.getexif())
            (self.home / "current.jpg").write_bytes(jpeg)
            with self.assertRaisesRegex(ValueError, "similar"):
                generate(self.home, spec, {})
            im.paste("black", (0, 0, 704, 384))
            with self.assertRaisesRegex(ValueError, "Blank"):
                generate(self.home, spec, {})
            self.assertFalse(list(self.home.glob("canvas-*")))
