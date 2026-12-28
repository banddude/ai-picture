"""Local, text-only diffusion. Camera pixels never enter the image generator."""
from __future__ import annotations

from colorsys import rgb_to_hsv
from io import BytesIO
from pathlib import Path
from random import Random
import subprocess
import tempfile

from PIL import Image, ImageChops, ImageFilter, ImageOps, ImageStat


# Keep the inputs closed. Only these editorial choices can enter the prompt.
SUBJECTS = {
    "dog": "a little tan Chihuahua with enormous ears and a red scarf",
    "animal": "a little golden Chihuahua with very big ears",
    "cat": "a giant orange cat curled up asleep",
    "castle": "a gigantic teddy bear guarding a fairy tale castle",
    "skateboard": "a skater in a yellow helmet surfing the sidewalk on a skateboard",
    "bird": "a great blue heron gliding low",
    "books": "an open book with a tiny enchanted forest growing from its pages",
    "flowers": "giant orange California poppies",
    "vehicle": "a vintage turquoise station wagon with a canoe on the roof",
    "package": "a paper parcel unfolding into a flock of origami cranes",
    "person": "a lone traveler in a red raincoat seen from behind",
    "sails": "a little sailboat with a bright ochre sail floating in the sky",
    "clouds": "towering clouds in the shape of whales",
    "trees": "a grove of towering eucalyptus trees",
    "sun": "a huge glowing sun",
    "moon": "a luminous crescent moon",
}
PLACES = (
    "on a hillside above the blue rooftops of Silver Lake",
    "in a sunken garden of enormous ferns and white stone arches",
    "beside a striped lighthouse on the rugged Big Sur coast",
    "high above the clouds on an island floating in the sky",
    "among Joshua trees and massive pink boulders in the Mojave desert",
    "on a winding path through towering California redwoods",
    "on a stone bridge crossing a turquoise waterfall",
    "among glowing paper lanterns beside a winding canal",
    "at the foot of the white domes of Griffith Observatory",
    "beside an old train climbing a steep alpine pass",
    "at a tiny harbor lined with colorful cliffside cottages",
    "in a hidden cove surrounded by crashing ocean waves",
    "in an orchard with snow capped mountains in the distance",
    "in a canyon of giant golden sandstone spires",
    "beside the reflections of palm trees on a glassy lake",
    "by a ferris wheel on a pier over the Pacific",
)
LEADS = (
    "a red cable car hanging high over a pine valley",
    "a fleet of striped hot air balloons",
    "a bright blue whale swimming through clouds",
    "a tiny cabin with warm glowing windows",
    "a flock of white cranes taking flight",
    "an enormous glowing glass greenhouse",
    "a trail of wildflowers blowing in the wind",
    "two soaring red kites with long ribbons",
    "a white fox crossing a field of lupines",
    "a golden airship with sails",
)
STYLES = (
    "hand painted gouache illustration, bold shapes and dry brush textures",
    "Japanese woodblock landscape print, flowing lines, rich indigo shadows",
    "luminous impressionist oil painting, thick textured brush strokes",
    "whimsical watercolor storybook landscape, delicate ink outlines",
    "mid century modern screen print, layered paper cut shapes, bold composition",
    "dreamlike pastel painting, soft edges, expressive strokes on textured paper",
)
HUES = ("vermilion", "amber", "gold", "lime green", "jade", "sea green",
        "turquoise", "cerulean", "cobalt", "lavender", "orchid", "coral pink")


def accent(swatches):
    for swatch in swatches:
        try:
            r, g, b = bytes.fromhex(swatch.lstrip("#"))
        except (ValueError, AttributeError):
            continue
        h, s, v = rgb_to_hsv(r / 255, g / 255, b / 255)
        if s > .15 and v > .18:
            return HUES[round(h * len(HUES)) % len(HUES)]
    return "warm ochre"


def direction(spec, previous):
    """Change both the location and the medium. Favor a pet or toy over a person."""
    rng = Random(spec["seed"])

    def pick(key, options):
        return rng.choice([i for i in range(len(options)) if i != previous.get(key)])

    place = pick("place", PLACES)
    style = pick("style", STYLES)
    lead = pick("lead", LEADS)
    subject = next((SUBJECTS[k] for k in SUBJECTS if k in spec["objects"]), LEADS[lead])
    hour = spec["hour"]
    light = ("starlit night, glowing lights" if hour < 5 or hour >= 20 else
             "rosy sunrise, lavender mist" if hour < 8 else
             "clear morning light" if hour < 12 else
             "sunlit afternoon, crisp shadows" if hour < 16 else
             "golden sunset, long shadows" if hour < 18 else "blue twilight, warm lights")
    prompt = (f"{STYLES[style]} of {subject} {PLACES[place]}, {light}, "
              f"{accent(spec['palette'])} accents, atmospheric depth, cinematic wide landscape")
    return prompt, {"place": place, "style": style, "lead": lead}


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
    clean = ImageOps.fit(image.convert("RGB"), (3840, 2160), Image.Resampling.LANCZOS)
    clean = clean.filter(ImageFilter.UnsharpMask(radius=3, percent=65, threshold=4))
    result = BytesIO()
    clean.save(result, "JPEG", quality=95, subsampling=0)
    return result.getvalue()


def generate(home, spec, previous):
    engine = Path(home) / "engine"
    prompt, indices = direction(spec, previous)
    old = Path(home) / "current.jpg"
    with tempfile.TemporaryDirectory(dir=home, prefix="canvas-") as scratch:
        output = Path(scratch) / "print.png"
        args = [str(engine / "cpu/build/bin/sd-cli"), "-m", str(engine / "sd_turbo_q8_0.gguf"),
                "--taesd", str(engine / "taesd.safetensors"), "-t", "2",
                "-W", "704", "-H", "384", "--steps", "1", "--cfg-scale", "1",
                "--sampling-method", "euler_a", "--prediction", "eps",
                "-s", str(spec["seed"]), "-p", prompt, "-o", str(output)]
        subprocess.run(args, cwd=scratch, check=True, timeout=240, stdin=subprocess.DEVNULL,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        with Image.open(output) as im:
            if im.size != (704, 384) or im.format != "PNG":
                raise ValueError("Unexpected diffusion output")
            check_composition(im)
            if old.is_file():
                with Image.open(old) as before:
                    before.draft("RGB", (320, 180))
                    if difference(before, im) < 18:
                        raise ValueError("Composition too similar")
            return finish(im), indices
