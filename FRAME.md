# Reservoir

Reservoir paints a changing view of the Los Angeles hills for a landscape Samsung Frame. The television displays ordinary 3840 × 2160 JPEGs in native Art Mode. The computer does all the work. There is no browser tab to leave open.

## What changes

The landscape has a stable composition throughout the day. Local time moves the light and the sky. A new day changes the view. Colors from the room tint the ink, and each print carries a little of the previous print forward. A dog can appear on the terrace, a book can appear on the wall, and a toy bear can call up a distant castle.

The optional vision step uses the [OpenCV Zoo YOLOX object detector](https://github.com/opencv/opencv_zoo/tree/main/models/object_detection_yolox) on the CPU. Only a small set of object classes can affect the print. Some details such as the sailboats also occur by design. The painting itself uses a custom drawing and pigment renderer, with no text prompt or diffusion service.

## Operating the installation

Use the TV remote normally. Leaving Art Mode suspends updates. Choosing a different picture in Art Mode also suspends them. Selecting the most recent Reservoir picture allows the next scheduled update. Selecting an older one lets you keep it on screen.

The macOS agent runs every five minutes while the server user is logged in. It attempts a new painting at most once per 15 minutes, when there has been motion since the last update or the local hour has changed. It samples a still at the time of the check. Brief events can be missed. With a camera offline or disabled, the light continues to change hourly. The service does not send power or input commands.

Run commands from the repository directory using the Python environment installed below. Set `ART_HOME` to the private directory containing the installation's `config.json`.

| Action | Command |
| --- | --- |
| Check Art Mode and selection | `python -m frame status --home "$ART_HOME"` |
| Leave the current print in place and pause updates | `python -m frame pause --home "$ART_HOME"` |
| Continue with just the changing light | `python -m frame camera-off --home "$ART_HOME"` |
| Reconnect the configured camera | `python -m frame camera-on --home "$ART_HOME"` |
| Resume and request a new print in Art Mode | `python -m frame resume --home "$ART_HOME"` |
| Pause and return to the previous selection if our verified print is still active | `python -m frame restore --home "$ART_HOME"` |
| Uninstall automatic updates | `python -m frame.launch remove --home "$ART_HOME"` |

The current painting is saved as `current.jpg` beside the private configuration. A paused job stays paused across reboots. If the TV is off during a restore, leave it paused and repeat the restore in Art Mode.

## Camera and data handling

The helper requests at most one reduced-size still from a single exact camera name. If the name is ambiguous, offline or marked private, it does not request the image. It never requests audio, recording history or a video stream. A still travels in a local subprocess pipe and is discarded after processing. It is never written by the app, sent to the television, put in a log, or transmitted to a cloud model. No face recognition or person history is used. The camera's own recording and retention settings are unchanged.

The private directory holds the current generated painting, a short list of pigments and drawn motifs, timing and selection state, a single job result, and the upload ledger. Paired sets may also have a local token. Keep this directory outside the checkout. The TV keeps up to five recent prints in normal operation. Removal requires matching an upload ID with the recorded hash of its TV thumbnail. The service skips favorites reported by the TV and stops new uploads at 20 tracked entries if it cannot safely reclaim space. Preserve the ledger when upgrading.

## Install on another Mac

Use Python 3.11. The original webcam demo has separate dependencies. Use a private directory on the home LAN server.

```sh
umask 077
export ART_HOME="$HOME/.local/share/living-art"
mkdir -p "$ART_HOME"
python3.11 -m venv "$ART_HOME/.venv"
source "$ART_HOME/.venv/bin/activate"
python -m pip install -r requirements-frame.txt
python -m unittest discover -s tests
```

Create `$ART_HOME/config.json` with the TV's private address or its Bonjour name. The camera is optional.

```json
{
  "host": "frame.local",
  "port": 8002,
  "timezone": "America/Los_Angeles"
}
```

Port 8002 can require the remote to approve Living Room Art. Some already-paired sets use the unencrypted LAN port 8001 with the default Samsung remote name. Use it only on a trusted network. If an existing clock controller supplies a JSON settings file with a `mode` field, configure its absolute path in `clock_settings`. Only explicit `art` permits updates. A missing, unreadable or different mode suspends painting. The service shares the neighboring `presence-decision.lock` with that controller.

For Protect, set `camera` to the unique camera name and `protect_python` to the absolute path of an interpreter with `uiprotect` installed (tested with 16.16.1). Use a local read-only account. Provide `UNIFI_HOST` (private IPv4), `UNIFI_USERNAME` and `UNIFI_PASSWORD` via the machine's secret manager in the helper environment. Interactive shell variables do not automatically reach launchd. Existing AIVA installations can instead set `aiva_home` to the local installation root for its UniFi secret provider. Leave TLS validation enabled where possible. The explicit `local_self_signed` compatibility option disables certificate validation for legacy self-signed LAN installations.

Download and verify the vision model once if using Protect.

```sh
(
  set -e
  cd "$ART_HOME"
  curl -fLSs --proto '=https' --proto-redir '=https' --max-time 120 \
    https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/object_detection_yolox/object_detection_yolox_2022nov.onnx -o model.part
  echo 'c5c2d13e59ae883e6af3b45daea64af4833a4951c92d116ec270d9ddbe998063  model.part' | shasum -a 256 -c -
  mv model.part yolox.onnx
)
```

Put the television in Art Mode, then run the first update. Confirm that `selected` is true. A working camera reports `last_source` as `local`.

```sh
python -m frame tick --home "$ART_HOME"
python -m frame status --home "$ART_HOME"
python -m frame.launch install --home "$ART_HOME"
```

The installation stays on the checked-out revision until you update it. The agent runs once per interval and exits. An idle agent between checks is expected. Inspect `status.json` for its latest result. A resting job has not reached the minimum interval. A quiet result means no new motion was reported. A deferred result means the display was not confirmed. Never clear the upload ledger to work around a limit without first reviewing the stored artwork.
