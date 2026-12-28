"""Single-use UniFi helper. Invoke only through the local private pipe."""
from __future__ import annotations

import asyncio
import ipaddress
import json
import logging
import os
from pathlib import Path
import sys
import time


EVENT_WINDOW = 15 * 60
SMART_EVENTS = ("smartDetectZone", "smartDetectLine", "smartDetectLoiterZone")
SUBJECTS = ("animal", "person", "vehicle", "package")


def credentials():
    # Prefer the machine's existing provider, never pass a password on a command line.
    if "FRAME_AIVA_HOME" in os.environ:
        root = Path(os.environ["FRAME_AIVA_HOME"]).expanduser()
        sys.path.insert(0, str(root / "modules/unifi/scripts"))
        from camera_transcribe import secret
        def value(key):
            return secret("UNIFI_" + key, root)
    else:
        def value(key):
            return os.environ["UNIFI_" + key]
    host = value("HOST")
    addr = ipaddress.IPv4Address(host)
    if not any(addr in ipaddress.ip_network(net) for net in
               ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")):
        raise ValueError("Expected a LAN controller")
    return host, value("USERNAME"), value("PASSWORD")


def select(cameras, name):
    choices = [c for c in cameras if c.name and c.name.casefold() == name.casefold()]
    if len(choices) != 1 or not choices[0].is_connected or choices[0].is_privacy_on:
        return None
    return choices[0]


def summarize(camera, rows, since, now):
    """Reduce recent, scoped event metadata to a trigger and generic subjects."""
    motion = getattr(camera, "last_motion", None)
    moved = bool(motion and since < motion.timestamp() <= now)
    subjects = []
    for row in rows:
        # Enforce scope and time locally even when Protect ignores query filters.
        if not isinstance(row, dict) or row.get("camera") != str(camera.id):
            continue
        start = row.get("start")
        if not isinstance(start, (int, float)) or not since * 1000 < start <= now * 1000:
            continue
        if row.get("type") == "motion":
            moved = True
        elif row.get("type") in SMART_EVENTS:
            kinds = row.get("smartDetectTypes")
            if isinstance(kinds, list):
                subjects.extend(s for s in SUBJECTS if s in kinds and s not in subjects)
    if subjects:
        return "smart", subjects
    return ("motion" if moved else "quiet"), []


async def recent_activity(client, camera, fresh_after):
    # Capture brief events during the cooldown, never anything before the last
    # accepted painting or more than 15 minutes ago. No recordings or thumbnails.
    now = time.time()
    since = max(now - EVENT_WINDOW, fresh_after)
    if since >= now:
        return "quiet", []
    params = {
        "cameras": [str(camera.id)], "types": ["motion", *SMART_EVENTS],
        "start": int(since * 1000), "end": int(now * 1000),
        "orderDirection": "DESC", "limit": 100, "withoutDescriptions": "true",
    }
    try:
        rows = await asyncio.wait_for(client.api_request_list("events", params=params), 8)
    except Exception:
        # A camera may grant live access but not event access.
        status, _ = summarize(camera, [], since, now)
        return ("motion" if status == "motion" else "unavailable"), []
    return summarize(camera, rows, since, now)


async def snapshot(name, fresh_after, *, events_only=False):
    from uiprotect import ProtectApiClient
    host, user, password = credentials()
    client = ProtectApiClient(host, 443, username=user, password=password,
                              verify_ssl=os.environ.get("FRAME_LOCAL_SELF_SIGNED") != "1",
                              store_sessions=False)
    try:
        bootstrap = await asyncio.wait_for(client.get_bootstrap(), 16)
        camera = select(bootstrap.cameras.values(), name)
        if camera is None:
            return 3
        if events_only:
            print(json.dumps(await recent_activity(client, camera, fresh_after)))
            return 0
        # If motion reporting is missing, periodic samples still work.
        motion = getattr(camera, "last_motion", None)
        if fresh_after and motion and motion.timestamp() <= fresh_after:
            return 4
        jpeg = await asyncio.wait_for(
            client.get_camera_snapshot(str(camera.id), width=960), 12)
        if not jpeg or len(jpeg) > 8_000_000 or not jpeg.startswith(b"\xff\xd8"):
            return 5
        sys.stdout.buffer.write(jpeg)
        return 0
    finally:
        await client.close_session()


if __name__ == "__main__":
    logging.disable(logging.CRITICAL)
    if sys.stdout.isatty():
        sys.exit("Run through the painting service, not a terminal.")
    try:
        if sys.argv[3:] not in ([], ["--events"]):
            raise ValueError("Unexpected helper mode")
        result = asyncio.run(snapshot(sys.argv[1], float(sys.argv[2]),
                                      events_only=bool(sys.argv[3:])))
    except Exception:
        result = 5
    sys.exit(result)
