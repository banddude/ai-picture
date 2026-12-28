from datetime import timedelta
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from unittest.mock import patch
import unittest

from PIL import Image, ImageChops

from frame.service import load, save
from frame.studio import canvas, direction, generate, check_composition
from frame.vision import reference
import test_service as base
from test_service import NOW, image


class LiveStudio(unittest.TestCase):
    patched = base.ServiceTest.patched

    def setUp(self):
        base.ServiceTest.setUp(self)
        self.app.cfg["renderer"] = "sd-turbo"
        save(self.app.config, self.app.cfg)
        self.print = image()
        self.tv.ledger = self.home / "uploads.json"
        save(self.tv.ledger, [{"id": "new", "image": sha256(self.print).hexdigest()}])
        self.still = self.patched("frame.service.reference", ("local", b"private"))
        self.city = self.patched("frame.service.conditions",
                                 {"weather": "11 C", "light": "sunrise 06:03", "weather_source": "test"})
        self.draw = self.patched("frame.service.generate", (self.print, {"mode": "img2img"}))
        self.assertEqual(self.app.pass_once(now=NOW), "displayed-local")
        self.tv.current_id.return_value = "new"

    def at(self, minutes, **opts):
        return self.app.pass_once(now=NOW+timedelta(minutes=minutes), **opts)

    def test_motion_and_smart_events_do_not_script_the_art(self):
        self.activity.return_value = "smart", ["animal", "person"]
        self.assertEqual(self.at(4), "resting")
        self.assertEqual(self.activity.call_count, 1)
        self.assertEqual(self.at(5), "displayed-local")
        self.activity.assert_called_with(self.app.cfg, NOW.timestamp())
        data = self.draw.call_args.args[1]
        self.assertEqual(data["prior"], self.print)
        self.assertEqual(data["still"], b"private")
        self.assertNotIn("objects", data)
        self.assertIn("09:16", data["local_time"])
        self.assertEqual(load(self.app.record)["reason"], "smart")
        for key in ("animal", "person", "private", "caption", "still", "objects", "palette"):
            self.assertNotIn(key, self.app.record.read_text())
        self.render.assert_not_called()
        self.read.assert_not_called()

    def test_motion_does_not_replace_hourly_or_request_idle_stills(self):
        self.assertEqual(self.at(5), "quiet")
        self.activity.return_value = "motion", []
        self.assertEqual(self.at(9), "resting")
        self.assertEqual(self.still.call_count, 1)
        self.assertEqual(self.city.call_count, 1)
        self.assertEqual(self.at(10), "displayed-local")
        self.assertEqual(load(self.app.record)["reason"], "motion")
        self.activity.return_value = "unavailable", []
        self.still.return_value = "unavailable", None
        self.assertEqual(self.at(49), "displayed-unavailable")
        self.assertIsNone(self.draw.call_args.args[1]["still"])
        self.assertEqual(self.draw.call_args.args[1]["prior"], self.print)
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

    def test_mismatched_art_is_never_sent_to_generator(self):
        (self.home / "current.jpg").write_bytes(b"foreign")
        with self.assertRaisesRegex(ValueError, "verification"):
            self.at(60)
        self.assertEqual(self.draw.call_count, 1)

    def test_no_inputs_never_use_template(self):
        self.still.return_value = "disabled", None
        self.app.record.unlink()
        self.assertEqual(self.at(60), "no-reference")
        self.assertEqual(self.draw.call_count, 1)
        self.render.assert_not_called()

    def test_weather_time_and_vision_are_only_context(self):
        data = {"conditions": self.city.return_value, "local_time": "01 May 15:30"}
        self.assertEqual(direction(data, ["first reference", "second reference"]),
                         "Use the images to create the next painting.\nfirst reference\nsecond reference\n"
                         "Current weather and date/time: 11 C, 01 May 15:30, sunrise 06:03")
        data["conditions"] = {}
        self.assertEqual(direction(data, []), "Use the images to create the next painting.\n"
                         "Current weather and date/time: 01 May 15:30")

    def test_redacted_camera_guide_and_prior_both_influence_initial_pixels(self):
        raw = BytesIO()
        im = Image.new("RGB", (960, 540), "white")
        im.paste("red", (0, 0, 480, 540))
        im.save(raw, "JPEG")
        mixed = canvas(self.print, raw.getvalue())
        self.assertEqual(mixed.size, (704, 384))
        for single in (canvas(None, raw.getvalue()), canvas(self.print, None)):
            self.assertIsNotNone(ImageChops.difference(mixed, single).getbbox())

    @patch("frame.vision._request")
    def test_reference_respects_disabled_and_privacy(self, req):
        self.assertEqual(reference({}), ("disabled", None))
        req.assert_not_called()
        req.return_value.returncode = 3
        req.return_value.stdout = b"never emit"
        self.assertEqual(reference({"camera": "x"}), ("private-or-offline", None))
        req.return_value.returncode = 0
        self.assertEqual(reference({"camera": "x"}), ("unavailable", None))

    def test_reject_denoising_failure(self):
        noisy = Image.new("L", (704, 384))
        noisy.putdata(bytes([0, 255]) * (704 * 384 // 2))
        with self.assertRaisesRegex(ValueError, "Noisy"):
            check_composition(noisy)

    @patch("frame.studio.caption", return_value="image content")
    def test_engine_contract_and_near_duplicate_rejection(self, describe):
        camera = BytesIO()
        Image.new("RGB", (960, 540), "blue").save(camera, "JPEG")
        spec = {"prior": self.print, "still": camera.getvalue(), "seed": 5,
                "conditions": {}, "local_time": "2026-12-28 11:30 PST"}
        im = Image.new("RGB", (704, 384), "black")
        im.paste("white", (352, 0, 704, 384))
        def fake(args, **kw):
            self.assertTrue(kw["timeout"] > 0)
            self.assertTrue(Path(args[args.index("--init-img")+1]).exists())
            self.assertEqual(args[args.index("--sigmas")+1].split(",")[-1], "0")
            im.save(args[args.index("-o")+1])
        with patch("frame.studio.subprocess.run", side_effect=fake):
            jpeg, meta = generate(self.home, spec, {"current": "MY_2"})
            self.assertEqual(describe.call_count, 2)
            self.assertEqual(meta["parent"], "MY_2")
            with Image.open(BytesIO(jpeg)) as actual:
                self.assertEqual(actual.size, (3840, 2160))
                self.assertEqual(actual.format, "JPEG")
                self.assertFalse(actual.getexif())
            spec.update(prior=jpeg, still=None)
            with self.assertRaisesRegex(ValueError, "similar"):
                generate(self.home, spec, {})
            im.paste("black", (0, 0, 704, 384))
            with self.assertRaisesRegex(ValueError, "Blank"):
                generate(self.home, spec, {})
            self.assertFalse(list(self.home.glob("canvas-*")))
