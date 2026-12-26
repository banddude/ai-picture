"""Local Art Mode delivery for Samsung The Frame (samsungtvws 3.0.7)."""
from __future__ import annotations

import hashlib
import ipaddress
from io import BytesIO
import json
import logging
import os
from pathlib import Path
import re
import tempfile
import time
from contextlib import contextmanager

from PIL import Image, ImageChops, ImageStat


class FrameError(RuntimeError):
    """A user-safe message. Raw websocket errors can include pairing data."""


def _private_write(path: Path, value: str) -> None:
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False) as tmp:
        try:
            tmp.write(value)
            tmp.flush()
            os.fsync(tmp.fileno())
            os.replace(tmp.name, path)
        finally:
            Path(tmp.name).unlink(missing_ok=True)


def _power_on(host):
    """Do not even open an Art socket if TV power cannot be confirmed."""
    from samsungtvws import SamsungTVWS

    info = SamsungTVWS(host=host, port=8001, timeout=3).rest_device_info()
    device = info.get("device") if isinstance(info, dict) else None
    return isinstance(device, dict) and device.get("PowerState") == "on"


def _client(host, port, token):
    from samsungtvws import SamsungTVWS

    # The library logs pairing secrets at INFO and websocket URLs at DEBUG.
    for module in ("connection", "helper", "art.art"):
        logging.getLogger("samsungtvws." + module).setLevel(logging.ERROR)
    if port == 8001:
        # Retain the existing TV-side approval under the default remote name.
        return SamsungTVWS(host=host, port=port, timeout=12, key_press_delay=0.1).art()
    return SamsungTVWS(host=host, port=port, token=token, name="Living Room Art",
                       timeout=12 if token else 35, key_press_delay=0.1).art()


def _swatch(image):
    with Image.open(BytesIO(image)) as im:
        if im.width * im.height > 12_000_000:
            raise ValueError("Unexpected artwork dimensions")
        im.draft("RGB", (160, 90))
        return im.convert("RGB").resize((32, 18), Image.Resampling.BOX)


def _thumbnail_digest(art, cid, source=None):
    """The TV can reuse IDs after a manual deletion. Never prune by ID alone."""
    version = str(art.get_api_version())
    if version == "0.97" or version.startswith("2."):
        data = art.get_thumbnail(cid)
    else:
        try:
            result = art.get_thumbnail_list([cid])
        except Exception:
            # Older firmware supports only the single-image request.
            data = art.get_thumbnail(cid)
        else:
            if len(result) != 1:
                return None
            data = next(iter(result.values()))
    if not isinstance(data, (bytes, bytearray)) or len(data) < 100:
        return None
    if source is not None:
        # An image_added event could belong to another simultaneous upload.
        # Check a small RGB sample before enrolling the ID for future cleanup.
        diff = ImageChops.difference(_swatch(data), _swatch(source))
        if max(ImageStat.Stat(diff).rms) > 16:
            return None
    return hashlib.sha256(data).hexdigest()


class FrameTV:
    KEEP = 5
    LIMIT = 20

    def __init__(self, host: str, state_dir: Path, port: int = 8002):
        host = host.strip().lower().rstrip(".")
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,62}\.local", host):
            try:
                address = ipaddress.IPv4Address(host)
            except ValueError:
                raise FrameError("Set the Frame TV's LAN IPv4 address or .local name.") from None
            if not any(address in ipaddress.ip_network(net) for net in
                       ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")):
                raise FrameError("The Frame TV must be on a private network.")
        if port not in (8001, 8002):
            raise FrameError("TV port must be 8001 or 8002.")
        self.host = host
        self.port = port
        self.directory = Path(state_dir) / ("samsung-" + hashlib.sha256(host.encode()).hexdigest()[:16])
        self.directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.directory.chmod(0o700)
        self.token_file = self.directory / "pairing.token"
        self.ledger = self.directory / "uploads.json"

    @contextmanager
    def _session(self):
        try:
            if not _power_on(self.host):
                yield None
                return
            token = self.token_file.read_text().strip() if self.token_file.exists() else None
            with _client(self.host, self.port, token) as art:
                try:
                    yield art if art.get_artmode() == "on" else None
                finally:
                    if self.port == 8002 and art.token and str(art.token) != token:
                        _private_write(self.token_file, str(art.token))
        except FrameError:
            raise
        except ImportError:
            raise FrameError("Install samsungtvws==3.0.7 for TV delivery.") from None
        except Exception as exc:
            name = "Living Room Art" if self.port == 8002 else "SamsungTvRemote"
            raise FrameError(
                f"Frame TV communication failed ({type(exc).__name__}). Check the LAN "
                f"and approve {name} on the TV if prompted."
            ) from None

    def is_art_mode(self) -> bool:
        with self._session() as art:
            return art is not None

    def current_id(self) -> str | None:
        with self._session() as art:
            if art is None:
                return None
            result = art.get_current()
            cid = result.get("content_id") if isinstance(result, dict) else None
            return cid if isinstance(cid, str) and cid.strip() else None

    def _active(self, art):
        return _power_on(self.host) and art.get_artmode() == "on"

    def publish(self, jpeg: bytes, *, expected_id: str | None = None) -> str | None:
        """Confirm display or defer if Art Mode ends or a viewer changes the artwork."""
        if not isinstance(jpeg, bytes) or not jpeg.startswith(b"\xff\xd8\xff") or not jpeg.endswith(b"\xff\xd9"):
            raise FrameError("Expected JPEG artwork.")
        with self._session() as art:
            if art is None:
                return None
            if expected_id is not None and (
                not expected_id or art.get_current().get("content_id") != expected_id
            ):
                return None
            digest = hashlib.sha256(jpeg).hexdigest()
            rows = json.loads(self.ledger.read_text()) if self.ledger.exists() else []
            # Remember uploads immediately, even if the viewer leaves Art Mode
            # mid-transfer. Only re-select a verified copy on a retry.
            last = rows[-1] if rows else None
            cid = None
            if last and last["image"] == digest:
                if art.get_current().get("content_id") == last["id"]:
                    return last["id"] if self._active(art) else None
                if last["thumb"] and _thumbnail_digest(art, last["id"]) == last["thumb"]:
                    cid = last["id"]
            if cid is None:
                if len(rows) >= self.LIMIT:
                    raise FrameError("Frame upload limit reached. Check the TV's art collection and local ledger.")
                if last and last["image"] == digest and not self._active(art):
                    return None
                cid = art.upload(jpeg, file_type="jpg", matte="none")
                if not isinstance(cid, str) or not re.fullmatch(r"[\w.-]{1,128}", cid):
                    raise FrameError("The TV did not return an artwork ID.")
                rows = [row for row in rows if row["id"] != cid]
                rows.append({"id": cid, "image": digest, "thumb": None})
                _private_write(self.ledger, json.dumps(rows))

            if not self._active(art):
                return None
            if expected_id is not None and art.get_current().get("content_id") not in (expected_id, cid):
                return None
            art.select_image(cid, show=True)
            for delay in (0.2, 0.5, 1, 2):
                time.sleep(delay)
                if not self._active(art):
                    return None
                if art.get_current().get("content_id") == cid:
                    break
            else:
                raise FrameError("TV did not confirm the new artwork.")

            # Keep confirmed delivery successful if optional cleanup is unsupported.
            try:
                rows[-1]["thumb"] = _thumbnail_digest(art, cid, source=jpeg)
                _private_write(self.ledger, json.dumps(rows))
                if rows[-1]["thumb"] and len(rows) > self.KEEP:
                    self._prune(art, rows)
            except Exception:
                logging.getLogger(__name__).warning("Frame cleanup deferred. Uploads retained.")
            return cid

    def _prune(self, art, rows):
        # Only consider this app's older, verified uploads on the same TV.
        current = rows[-1]["id"]
        items = art.available()
        ids = {i["content_id"] for i in items}
        favorites = {
            i["content_id"] for i in items
            if i.get("category_id") == "MY-C0004"
            or str(i.get("favorite", "off")).lower() not in ("off", "false", "0")
        }
        for row in rows[:-self.KEEP]:
            old = row["id"]
            if old == current or not old.startswith("MY_") or not row["thumb"]:
                continue
            if old not in ids or old in favorites:
                continue
            if _thumbnail_digest(art, old) != row["thumb"]:
                continue
            if art.get_current().get("content_id") != current or not self._active(art):
                return
            if art.delete(old) is True:
                rows.remove(row)
                _private_write(self.ledger, json.dumps(rows))

    def restore(self, original: str, current: str) -> bool:
        """Return to the previous selection only when our latest print is still showing."""
        if not original or not current or not self.ledger.exists():
            return False
        rows = json.loads(self.ledger.read_text())
        row = next((r for r in rows if r["id"] == current), None)
        if not row or not row.get("thumb"):
            return False
        with self._session() as art:
            if art is None or art.get_current().get("content_id") != current:
                return False
            if _thumbnail_digest(art, current) != row["thumb"] or not self._active(art):
                return False
            if art.get_current().get("content_id") != current:
                return False
            art.select_image(original, show=True)
            time.sleep(.6)
            return art.get_current().get("content_id") == original
