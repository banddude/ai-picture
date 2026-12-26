"""Single-use UniFi helper. Invoke only through the local private pipe."""
from __future__ import annotations

import asyncio
import ipaddress
import logging
import os
from pathlib import Path
import sys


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


async def snapshot(name, fresh_after):
    from uiprotect import ProtectApiClient
    host, user, password = credentials()
    client = ProtectApiClient(host, 443, username=user, password=password,
                              verify_ssl=os.environ.get("FRAME_LOCAL_SELF_SIGNED") != "1",
                              store_sessions=False)
    try:
        await asyncio.wait_for(client.update(), 16)
        camera = select(client.bootstrap.cameras.values(), name)
        if camera is None:
            return 3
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
        result = asyncio.run(snapshot(sys.argv[1], float(sys.argv[2])))
    except Exception:
        result = 5
    sys.exit(result)
