"""Offline coverage for event-only Protect reads and generic visual cues."""
from contextlib import redirect_stdout
from datetime import datetime, timezone
import io
import json
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock, patch

import numpy as np

from frame.protect import recent_activity, snapshot, summarize
from frame.vision import activity, merge_motifs, objects


def camera(timestamp=None):
    return SimpleNamespace(id="target", name="Studio", is_connected=True, is_privacy_on=False,
                           last_motion=datetime.fromtimestamp(timestamp, timezone.utc) if timestamp else None)


def event(start, *kinds, cid="target", event_type="smartDetectZone"):
    return {"camera": cid, "type": event_type, "smartDetectTypes": list(kinds),
            "start": start * 1000, "metadata": {"ignored": "opaque"}}


class ProtectEvents(unittest.IsolatedAsyncioTestCase):
    def test_scope_time_and_category(self):
        rows = [event(81, "animal", cid="other"), event(20, "person"), event(101, "animal"),
                event(82, "face", "licensePlate"), event(83, "person", event_type="smartAudioDetect"),
                event(84, "person", event_type="motionless"), None, {"start": "corrupt"}]
        self.assertEqual(summarize(camera(), rows, 20, 100), ("quiet", []))
        rows.extend([event(92, "animal", "face"), event(91, "animal", "person"),
                     event(90, "vehicle", event_type="smartDetectLine"),
                     event(88, event_type="motion")])
        self.assertEqual(summarize(camera(), rows, 20, 100), ("smart", ["animal", "person", "vehicle"]))

    def test_motion_and_stale_delivery(self):
        self.assertEqual(summarize(camera(), [event(99, event_type="motion")], 90, 100), ("motion", []))
        self.assertEqual(summarize(camera(92), [], 90, 100), ("motion", []))
        self.assertEqual(summarize(camera(92), [], 92, 100), ("quiet", []))
        self.assertEqual(summarize(camera(102), [], 90, 100), ("quiet", []))

    async def test_bounded_query_and_motion_fallback(self):
        client = AsyncMock()
        client.api_request_list.return_value = [event(9001, "animal")]
        with patch("frame.protect.time.time", return_value=10_000):
            self.assertEqual(await recent_activity(client, camera(), 0), ("quiet", []))
            args = client.api_request_list.await_args
            self.assertEqual(args.args, ("events",))
            params = args.kwargs["params"]
            self.assertEqual(params["cameras"], ["target"])
            self.assertEqual(params["start"], 9_100_000)
            self.assertEqual(params["withoutDescriptions"], "true")
            client.api_request_list.side_effect = PermissionError()
            self.assertEqual(await recent_activity(client, camera(9998), 9997), ("motion", []))
            self.assertEqual(await recent_activity(client, camera(9998), 9998), ("unavailable", []))

    async def test_event_mode_never_requests_snapshot(self):
        client = AsyncMock()
        cam = camera()
        client.get_bootstrap.return_value = SimpleNamespace(cameras={cam.id: cam})
        client.api_request_list.return_value = [event(9701, "person")]
        module = SimpleNamespace(ProtectApiClient=Mock(return_value=client))
        out = io.StringIO()
        with patch.dict(sys.modules, {"uiprotect": module}), patch("frame.protect.time.time", return_value=10_000), \
                patch("frame.protect.credentials", return_value=("host", "name", "pw")), redirect_stdout(out):
            self.assertEqual(await snapshot("Studio", 9700, events_only=True), 0)
            self.assertEqual(json.loads(out.getvalue()), ["smart", ["person"]])
            cam.is_privacy_on = True
            self.assertEqual(await snapshot("Studio", 9700, events_only=True), 3)
            client.api_request_list.assert_awaited_once()
            client.get_camera_snapshot.assert_not_called()
            self.assertEqual(client.close_session.await_count, 2)

    def test_event_metadata_is_allowlisted(self):
        cfg = {"camera": "Studio", "protect_python": "python"}
        with patch("frame.vision.subprocess.run") as run:
            self.assertEqual(activity({}, 10), ("disabled", []))
            run.assert_not_called()
            run.return_value = SimpleNamespace(returncode=0, stdout=b'["smart", ["animal"]]')
            self.assertEqual(activity(cfg, 10), ("smart", ["animal"]))
            self.assertEqual(run.call_args.args[0][-1], "--events")
            run.return_value.stdout = b'["smart", ["private field"]]'
            self.assertEqual(activity(cfg, 10), ("unavailable", []))
            run.return_value.returncode = 3
            self.assertEqual(activity(cfg, 10), ("private-or-offline", []))

    def test_brief_native_and_local_matched_subject(self):
        preds = np.zeros((1, 3, 85))
        for row, cls in enumerate([0, 15, 0]):
            preds[0, row, 4] = 1
            preds[0, row, 5 + cls] = .95
        self.assertEqual(objects(preds), ["person", "cat"])
        self.assertEqual(merge_motifs(["animal", "person"], objects(preds)), ["cat", "person"])
        self.assertEqual(merge_motifs(["animal"], ["dog", "skateboard"]), ["dog", "skateboard"])
        self.assertEqual(merge_motifs(["person"], []), ["person"])
