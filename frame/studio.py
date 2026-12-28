"""Local image-to-image diffusion driven by the previous art and a transient still."""
from __future__ import annotations

from io import BytesIO
from pathlib import Path
import subprocess
import sys
import tempfile

from PIL import Image, ImageChops, ImageFilter, ImageStat


def caption(engine, raw):
    # A short-lived worker releases its model memory before diffusion starts.
    if not raw:
        return ""
    result = subprocess.run([sys.executable, str(Path(__file__).with_name("describe.py")),
                             str(engine / "eye")], input=raw, stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL, timeout=55, check=True)
    return result.stdout.decode("utf8").strip()


def direction(spec, captions):
    """All descriptive content comes from the images and measured conditions."""
    context = spec["conditions"]
    facts = [context.get("weather"), spec["local_time"], context.get("light")]
    lines = ["Use the images to create the next painting."]
    lines.extend(text for text in captions if text)
    lines.append("Current weather and date/time: " + ", ".join(x for x in facts if x))
    return "\n".join(lines)


def canvas(previous, still):
    """Preserve the last artwork's layout. The room contributes broad areas of color."""
    size = (704, 384)
    base = None
    if previous:
        with Image.open(BytesIO(previous)) as im:
            base = im.convert("RGB").resize(size, Image.Resampling.LANCZOS)
    if still:
        with Image.open(BytesIO(still)) as im:
            if im.width * im.height > 8_000_000:
                raise ValueError("Unexpected camera size")
            patch = im.convert("RGB").resize((24, 14), Image.Resampling.BOX)
        # The original still never goes to disk, diffusion, or the television.
        guide = patch.resize(size, Image.Resampling.BICUBIC)
        base = Image.blend(base, guide, .28) if base else guide
    return base


def difference(a, b):
    """Compare coarse areas, so a bit of grain or a moving sun doesn't qualify."""
    def tile(im):
        return im.convert("RGB").resize((48, 27), Image.Resampling.BOX)
    delta = ImageChops.difference(tile(a), tile(b))
    return sum(ImageStat.Stat(delta).mean) / 3


def check_composition(image):
    """Reject flat frames and incoherent high-frequency noise before upscaling."""
    light = image.convert("L")
    spread = ImageStat.Stat(light).stddev[0]
    if spread < 12:
        raise ValueError("Blank diffusion output")
    coarse = light.resize((24, 14), Image.Resampling.BOX)
    if ImageStat.Stat(coarse).stddev[0] < .44 * spread:
        raise ValueError("Noisy diffusion output")


def finish(image):
    """Make a borderless UHD JPEG. Strip the diffusion engine's PNG metadata."""
    clean = image.convert("RGB").resize((3840, 2160), Image.Resampling.LANCZOS)
    clean = clean.filter(ImageFilter.UnsharpMask(radius=3, percent=65, threshold=4))
    result = BytesIO()
    clean.save(result, "JPEG", quality=95, subsampling=0)
    return result.getvalue()


def generate(home, spec, previous):
    engine = Path(home) / "engine"
    old, still = spec["prior"], spec["still"]
    if not old and not still:
        raise ValueError("No image available")
    descriptions = [caption(engine, still), caption(engine, old)]
    prompt = direction(spec, descriptions)
    guide = canvas(old, still)
    with tempfile.TemporaryDirectory(dir=home, prefix="canvas-") as scratch:
        output = Path(scratch) / "print.png"
        start = Path(scratch) / "start.png"
        guide.save(start)
        # One ordinary SD Turbo step starts at maximum noise and erases the
        # source. Give that single step an intermediate starting sigma instead.
        args = [str(engine / "cpu/build/bin/sd-cli"), "-m", str(engine / "sd_turbo_q8_0.gguf"),
                "--taesd", str(engine / "taesd.safetensors"), "-t", "2",
                "-W", "704", "-H", "384", "--steps", "1", "--cfg-scale", "1",
                "--sampling-method", "euler_a", "--prediction", "eps",
                "--init-img", str(start), "--sigmas", "3.1,0", "--strength", "0.5",
                "-s", str(spec["seed"]), "-p", prompt, "-o", str(output)]
        subprocess.run(args, cwd=scratch, check=True, timeout=360, stdin=subprocess.DEVNULL,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        with Image.open(output) as im:
            if im.size != (704, 384) or im.format != "PNG":
                raise ValueError("Unexpected diffusion output")
            check_composition(im)
            if old:
                with Image.open(BytesIO(old)) as before:
                    before.draft("RGB", (320, 180))
                    if difference(before, im) < 9:
                        raise ValueError("Composition too similar")
            return finish(im), {"parent": previous.get("current") if old else None,
                                "weather_source": spec["conditions"].get("weather_source", ""),
                                "mode": "img2img"}
