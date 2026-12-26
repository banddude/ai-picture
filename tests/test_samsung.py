import json
from io import BytesIO
from pathlib import Path
from stat import S_IMODE
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import MagicMock, patch

from PIL import Image

from frame.samsung import FrameError, FrameTV


def jpeg(num=0, size=(320, 180)):
    data = BytesIO()
    Image.new("RGB", size, ((num * 33) % 255, 144, 173)).save(data, "JPEG")
    return data.getvalue()


def thumbnail(cid):
    return jpeg(int(cid[4:]), size=(160, 90))


class SamsungTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.tv = FrameTV("frame.local", self.root, port=8001)
        samsung = MagicMock()
        modules = patch.dict(sys.modules, samsungtvws=samsung)
        modules.start()
        self.addCleanup(modules.stop)
        sleep = patch("frame.samsung.time.sleep")
        sleep.start()
        self.addCleanup(sleep.stop)
        self.client = samsung.SamsungTVWS
        self.power = self.client.return_value.rest_device_info
        self.power.return_value = {"device": {"PowerState": "on"}}
        self.art = self.client.return_value.art.return_value
        self.art.__enter__.return_value = self.art
        self.art.token = "private-pairing"
        self.art.get_artmode.return_value = "on"
        self.art.get_api_version.return_value = "4.00"
        self.art.get_thumbnail_list.side_effect = lambda ids: {ids[0]: thumbnail(ids[0])}
        self.art.upload.side_effect = [f"MY_F{num:04}" for num in range(50)]
        self.art.get_current.return_value = {"content_id": "MY_F9876"}
        self.art.select_image.side_effect = self.select
        self.art.available.return_value = [
            {"content_id": f"MY_F{num:04}"} for num in range(50)
        ]
        self.art.delete.return_value = True

    def select(self, cid, show):
        self.assertTrue(show)
        self.art.get_current.return_value = {"content_id": cid}

    def tearDown(self):
        self.art.set_artmode.assert_not_called()
        self.client.return_value.send_key.assert_not_called()
        self.client.return_value.shortcuts.assert_not_called()
        self.assertEqual(self.art.__enter__.call_count, self.art.__exit__.call_count)

    def test_power_standby_or_unknown_never_opens_art_channel(self):
        for value in ("standby", "unknown", None, True):
            self.power.return_value = {"device": {"PowerState": value}}
            self.assertFalse(self.tv.is_art_mode())
            self.assertIsNone(self.tv.current_id())
            self.assertIsNone(self.tv.publish(jpeg()))
        self.client.return_value.art.assert_not_called()

    def test_art_off_or_unknown_never_uploads(self):
        for value in ("off", None, True, {"value": "on"}):
            self.art.get_artmode.return_value = value
            self.assertFalse(self.tv.is_art_mode())
            self.assertIsNone(self.tv.current_id())
            self.assertIsNone(self.tv.publish(jpeg()))
        self.art.upload.assert_not_called()
        self.art.get_current.assert_not_called()

    def test_default_remote_and_existing_art(self):
        self.assertTrue(self.tv.is_art_mode())
        self.assertEqual(self.tv.current_id(), "MY_F9876")
        self.assertEqual(self.client.call_args.kwargs["port"], 8001)
        self.assertNotIn("name", self.client.call_args.kwargs)
        self.assertNotIn("token", self.client.call_args.kwargs)
        self.assertFalse(self.tv.token_file.exists())
        self.art.get_current.return_value = {}
        self.assertIsNone(self.tv.current_id())

    def test_private_pairing_on_secure_port(self):
        secure = FrameTV("192.168.0.2", self.root)
        self.assertTrue(secure.is_art_mode())
        self.assertEqual(S_IMODE(secure.directory.stat().st_mode), 0o700)
        self.assertEqual(S_IMODE(secure.token_file.stat().st_mode), 0o600)
        self.assertTrue(secure.is_art_mode())
        self.assertEqual(self.client.call_args.kwargs["token"], "private-pairing")
        self.assertEqual(self.client.call_args.kwargs["port"], 8002)
        self.assertEqual(self.client.call_args.kwargs["name"], "Living Room Art")

    def test_upload_confirm_and_repeat(self):
        self.assertEqual(self.tv.publish(jpeg()), "MY_F0000")
        self.assertEqual(self.tv.publish(jpeg()), "MY_F0000")
        self.art.upload.assert_called_once_with(jpeg(), matte="none", file_type="jpg")
        self.art.select_image.assert_called_once_with("MY_F0000", show=True)
        self.assertEqual(S_IMODE(self.tv.ledger.stat().st_mode), 0o600)
        self.art.delete.assert_not_called()

    def test_mode_switched_during_upload(self):
        self.art.get_artmode.side_effect = ["on", "off"]
        self.assertIsNone(self.tv.publish(jpeg()))
        self.art.select_image.assert_not_called()
        self.art.delete.assert_not_called()

    def test_manual_override_while_rendering(self):
        self.assertIsNone(self.tv.publish(jpeg(), expected_id="MY_F1111"))
        self.art.upload.assert_not_called()
        self.art.select_image.assert_not_called()

    def test_manual_override_during_upload(self):
        self.art.get_current.side_effect = [
            {"content_id": "MY_F9876"}, {"content_id": "MY_F8765"}
        ]
        self.assertIsNone(self.tv.publish(jpeg(), expected_id="MY_F9876"))
        self.art.upload.assert_called_once()
        self.art.select_image.assert_not_called()

    def test_power_switched_while_uploading(self):
        self.power.side_effect = [self.power.return_value, {"device": {"PowerState": "standby"}}]
        self.assertIsNone(self.tv.publish(jpeg()))
        self.art.select_image.assert_not_called()

    def test_unconfirmed_display_never_prunes(self):
        self.tv.KEEP = 1
        self.tv.publish(jpeg())
        self.art.select_image.side_effect = None
        with self.assertRaisesRegex(FrameError, "confirm"):
            self.tv.publish(jpeg(1))
        self.art.delete.assert_not_called()

    def test_only_prunes_its_own_verified_older_work(self):
        for num in range(6):
            self.tv.publish(jpeg(num))
        self.art.delete.assert_called_once_with("MY_F0000")
        self.assertEqual(len(json.loads(self.tv.ledger.read_text())), 5)

    def test_favorite_and_reused_id_survive(self):
        self.tv.KEEP = 1
        self.tv.publish(jpeg())
        self.art.available.return_value.append({"content_id": "MY_F0000", "category_id": "MY-C0004"})
        self.tv.publish(jpeg(1))
        self.art.get_thumbnail_list.side_effect = lambda ids: {ids[0]: thumbnail("MY_F0002")}
        self.tv.publish(jpeg(2))
        self.art.delete.assert_not_called()

    def test_unrelated_upload_does_not_qualify_for_cleanup(self):
        self.tv.KEEP = 1
        self.art.get_thumbnail_list.side_effect = lambda ids: {ids[0]: thumbnail("MY_F0001")}
        self.tv.publish(jpeg(0))
        self.tv.publish(jpeg(1))
        self.assertIsNone(json.loads(self.tv.ledger.read_text())[0]["thumb"])
        self.art.delete.assert_not_called()

    def test_unsupported_thumbnails_confirm_delivery_without_delete(self):
        self.tv.KEEP = 1
        self.tv.LIMIT = 2
        self.art.get_thumbnail_list.side_effect = TimeoutError("sensitive")
        self.art.get_thumbnail.side_effect = TimeoutError("sensitive")
        with self.assertLogs("frame.samsung") as logs:
            for num in range(2):
                self.assertIsNotNone(self.tv.publish(jpeg(num)))
        self.assertNotIn("sensitive", str(logs.output))
        with self.assertRaisesRegex(FrameError, "limit"):
            self.tv.publish(jpeg(2))
        self.art.delete.assert_not_called()

    def test_legacy_thumbnail(self):
        self.art.get_api_version.return_value = "0.97"
        self.art.get_thumbnail.side_effect = thumbnail
        self.tv.publish(jpeg())
        self.art.get_thumbnail.assert_called_once_with("MY_F0000")
        self.art.get_thumbnail_list.assert_not_called()

    def test_2021_firmware_direct_thumbnail_and_expected_id(self):
        self.art.get_api_version.return_value = "2.03"
        self.art.get_thumbnail.side_effect = thumbnail
        self.assertEqual(self.tv.publish(jpeg(), expected_id="MY_F9876"), "MY_F0000")
        self.art.get_thumbnail.assert_called_once_with("MY_F0000")
        self.art.get_thumbnail_list.assert_not_called()
        self.assertIsNotNone(json.loads(self.tv.ledger.read_text())[0]["thumb"])

    def test_single_thumbnail_fallback(self):
        self.art.get_thumbnail_list.side_effect = ValueError("unsupported")
        self.art.get_thumbnail.side_effect = thumbnail
        self.assertEqual(self.tv.publish(jpeg()), "MY_F0000")
        self.assertIsNotNone(json.loads(self.tv.ledger.read_text())[0]["thumb"])

    def test_connection_failure_is_sanitized(self):
        self.art.get_artmode.side_effect = TimeoutError("sensitive")
        with self.assertRaises(FrameError) as cm:
            self.tv.publish(jpeg())
        self.assertNotIn("sensitive", str(cm.exception))
        self.art.upload.assert_not_called()

    def test_invalid_hosts_and_data_never_contact_tv(self):
        for host in ("8.8.8.8", "example.org", "https://frame.local", "127.0.0.1"):
            with self.assertRaises(FrameError):
                FrameTV(host, self.root)
        with self.assertRaises(FrameError):
            self.tv.publish(b"not artwork")
        self.client.assert_not_called()
