# Living Room Art

A Mac on the home network produces borderless 3840 × 2160 JPEGs for a Samsung Frame in native Art Mode. Set `"renderer": "sd-turbo"` in the private config to generate new compositions locally. Omitting the setting retains the original Reservoir landscape renderer.

## What changes

Each new print starts from the last verified painting and a fresh camera still. A local [ViT-GPT2 image captioner](https://huggingface.co/Xenova/vit-gpt2-image-captioning) reads the reference images separately. The model may misinterpret objects. The previous artwork supplies the composition, and a soft 24 × 14 color map from the room contributes 28% of the starting canvas. SD Turbo transforms that canvas using an intermediate noise level. The result appears as a new still on the TV.

The instruction is “Use the images to create the next painting.” The rest of the prompt consists of the model’s descriptions, local date and time, and available [Open-Meteo](https://open-meteo.com/) weather data for Los Angeles. The weather request uses city coordinates and never includes home or camera data. Temperature, precipitation, cloud cover, wind speed, sunrise and sunset come from the live response, cached for 15 minutes. When data is unavailable it is omitted. The service does not use news or event listings.

With the camera off, the painting and time can still advance. On first installation the camera can provide the initial image. If neither source is available the service waits. The old Reservoir renderer remains available as a separate mode.

The CPU engine uses [stable-diffusion.cpp](https://github.com/leejet/stable-diffusion.cpp), [SD Turbo](https://huggingface.co/stabilityai/sd-turbo) via an [8-bit checkpoint](https://huggingface.co/samoudi/sd-turbo-gguf), and [TAESD](https://huggingface.co/madebyollin/taesd). Review the corresponding model licenses before reuse. It draws at 704 × 384, checks for blank, noisy or nearly identical compositions, scales to UHD without repeatedly cropping the canvas. If generation fails, the previous selection remains on screen for a retry. The original Reservoir mode draws a stable landscape with small variations across a day.

## When a print changes

The Mac checks once a minute while the user is logged in. A change of local hour is enough, even when the room is quiet or the camera is unavailable. The new renderer waits at least five minutes between automatic prints. A smart event can trigger a print after five minutes, ordinary motion after ten. Events and hourly changes may share a print. Reservoir mode retains a 15-minute minimum.

On eligible checks the service asks Protect for motion and recent smart event metadata for the configured camera. It checks up to 15 minutes back, starting no earlier than the last successful sample. Detection classes decide when to render. Only visual inputs determine the subject, so a brief appearance can trigger art without being visible at sampling time. The original Reservoir mode uses the optional [YOLOX](https://github.com/opencv/opencv_zoo/tree/main/models/object_detection_yolox) model.

## Operating the installation

Leaving Art Mode or selecting another image pauses automatic changes. Select the latest generated picture to allow updates again. There are no power or input commands. A manual refresh respects the current selection, pause state and clock mode. Resume explicitly reclaims the display in Art Mode.

Run commands from the repository directory using the Python environment installed below. Set `ART_HOME` to the private directory containing the installation's `config.json`.

| Action | Command |
| --- | --- |
| Check Art Mode and selection | `python -m frame status --home "$ART_HOME"` |
| Request new art without taking over another selection | `python -m frame refresh --home "$ART_HOME"` |
| Leave the current print in place and pause updates | `python -m frame pause --home "$ART_HOME"` |
| Continue using the previous painting and local conditions | `python -m frame camera-off --home "$ART_HOME"` |
| Reconnect the configured camera | `python -m frame camera-on --home "$ART_HOME"` |
| Resume and request a new print in Art Mode | `python -m frame resume --home "$ART_HOME"` |
| Pause and return to the previous selection if our verified print is still active | `python -m frame restore --home "$ART_HOME"` |
| Uninstall automatic updates | `python -m frame.launch remove --home "$ART_HOME"` |

The current painting is saved as `current.jpg` beside the private configuration. A paused job stays paused across reboots. If the TV is off during a restore, leave it paused and repeat the restore in Art Mode.

## Camera and data handling

The helper requests at most one reduced-size still from a single exact camera name. If the name is ambiguous, offline or marked private, it does not request the image. It never requests audio, recording history or a video stream. A still travels in a local subprocess pipe and is discarded after processing. It is never written by the app, sent to the television, put in a log, or transmitted to a cloud model. No face recognition or person history is used. The camera's own recording and retention settings are unchanged.

The private directory holds the current generated painting, a short list of pigments and drawn motifs, timing and selection state, a single job result, and the upload ledger. The diffusion renderer records the parent artwork ID and weather source. It keeps no caption or camera history. Captions are local process inputs. The temporary working images include the abstracted color map and the rendered image and are removed when generation completes. Paired sets may also have a local token. Keep this directory outside the checkout. The TV keeps up to five recent prints in normal operation. Removal requires matching an upload ID with the recorded hash of its TV thumbnail. The service skips favorites reported by the TV and stops new uploads at 20 tracked entries if it cannot safely reclaim space. Preserve the ledger when upgrading.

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

For diffusion, install Git, CMake, Ninja and the macOS command line tools, then run `bash scripts/install_frame_engine.sh "$ART_HOME"`. The script pins revisions and verifies the diffusion, decoder and captioning model downloads. It does not need a cloud image service, API key, or listening port.

Create `$ART_HOME/config.json` with the TV's private address or its Bonjour name. The camera is optional.

```json
{
  "renderer": "sd-turbo",
  "host": "frame.local",
  "port": 8002,
  "timezone": "America/Los_Angeles"
}
```

Port 8002 can require the remote to approve Living Room Art. Some already-paired sets use the unencrypted LAN port 8001 with the default Samsung remote name. Use it only on a trusted network. If an existing clock controller supplies a JSON settings file with a `mode` field, configure its absolute path in `clock_settings`. Only explicit `art` permits updates. A missing, unreadable or different mode suspends painting. The service shares the neighboring `presence-decision.lock` with that controller.

For Protect, set `camera` to the unique camera name and `protect_python` to the absolute path of an interpreter with `uiprotect` installed (tested with 16.16.1). Use a local read-only account. Provide `UNIFI_HOST` (private IPv4), `UNIFI_USERNAME` and `UNIFI_PASSWORD` via the machine's secret manager in the helper environment. Interactive shell variables do not automatically reach launchd. Existing AIVA installations can instead set `aiva_home` to the local installation root for its UniFi secret provider. Leave TLS validation enabled where possible. The explicit `local_self_signed` compatibility option disables certificate validation for legacy self-signed LAN installations.

Only for the original Reservoir renderer with Protect, install its detector once.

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

When upgrading an existing installation, first run the old version's `python -m frame.launch remove --home "$ART_HOME"` before switching revisions to replace the five-minute LaunchAgent. Preserve the config, selection, ledger and current image. Install the engine and add the renderer setting. Use `refresh` in place of the first `tick` for an immediate print when the current selection is still active.

Put the television in Art Mode, then run the first update. Confirm that `selected` is true. A working camera reports `last_source` as `local`. A successful image-to-image update reports `mode` as `img2img`. Its `parent` is the preceding artwork ID when available.

```sh
python -m frame tick --home "$ART_HOME"
python -m frame status --home "$ART_HOME"
python -m frame.launch install --home "$ART_HOME"
```

The installation stays on the checked-out revision until you update it. The agent runs once per interval and exits. An idle agent between checks is expected. Inspect `status.json` for its latest result. A resting job has not reached the minimum interval. A quiet result means no new motion was reported. A deferred result means the display was not confirmed. Never clear the upload ledger to work around a limit without first reviewing the stored artwork.
