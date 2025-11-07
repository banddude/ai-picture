"""
Image-to-image generation using dual image inputs.
Takes the current captured image + previous generated image to create next output.
"""

import os
from pathlib import Path
from datetime import datetime
from PIL import Image
import torch
from diffusers import AutoPipelineForImage2Image
from diffusers.utils import load_image


class ImageToImageGenerator:
    """
    Generates images by blending/transforming two input images:
    1. Newly captured camera image
    2. Previously generated output image

    No text prompts - purely image-driven generation.
    """

    def __init__(
        self,
        model_name: str = "stabilityai/sdxl-turbo",
        output_dir: str = "./output",
        strength: float = 0.5,
        guidance_scale: float = 0.0
    ):
        """
        Initialize image-to-image pipeline.

        Args:
            model_name: Hugging Face model ID (SDXL-Turbo is fast and good for img2img)
            output_dir: Where to save generated images
            strength: How much to transform (0.0 = keep original, 1.0 = completely new)
            guidance_scale: 0.0 for SDXL-Turbo (it doesn't use prompts well)
        """
        self.model_name = model_name
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        self.strength = strength
        self.guidance_scale = guidance_scale

        print(f"  Loading {model_name}...")
        self.pipe = AutoPipelineForImage2Image.from_pretrained(
            model_name,
            torch_dtype=torch.float16,
            variant="fp16"
        )
        self.pipe.to("mps")  # Apple Silicon GPU
        print(f"  Model loaded!")

        self.last_generated_path = None

    def blend_images(self, img1_path: str, img2_path: str) -> Image.Image:
        """
        Blend two images together as the init image for img2img.
        Simple 50/50 blend.
        """
        img1 = Image.open(img1_path).convert("RGB")
        img2 = Image.open(img2_path).convert("RGB")

        # Resize to same dimensions (use smaller dimensions)
        w = min(img1.width, img2.width)
        h = min(img1.height, img2.height)

        img1 = img1.resize((w, h))
        img2 = img2.resize((w, h))

        # Blend 50/50
        blended = Image.blend(img1, img2, alpha=0.5)
        return blended

    def generate(self, camera_image_path: str) -> str:
        """
        Generate image from camera input + previous output.

        Args:
            camera_image_path: Path to newly captured camera image

        Returns:
            Path to generated image
        """
        # First generation: just use camera image
        if self.last_generated_path is None or not Path(self.last_generated_path).exists():
            print("  First generation - using camera image only")
            init_image = load_image(camera_image_path)
        else:
            print(f"  Blending camera image with previous output...")
            init_image = self.blend_images(camera_image_path, self.last_generated_path)

        # Resize to reasonable dimensions for speed
        init_image = init_image.resize((512, 512))

        # Generate with NO prompt (empty string)
        print(f"  Generating with strength={self.strength}...")

        result = self.pipe(
            prompt="",  # No text prompt!
            image=init_image,
            strength=self.strength,
            guidance_scale=self.guidance_scale,
            num_inference_steps=4  # SDXL-Turbo only needs 1-4 steps
        ).images[0]

        # Save output
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = self.output_dir / f"generated_{timestamp}.jpg"
        result.save(output_path, quality=95)

        # Remember this for next iteration
        self.last_generated_path = str(output_path)

        return str(output_path)


class ImageToImageGeneratorLocal:
    """
    Alternative using smaller local models for faster generation.
    Uses Stable Diffusion v1.5 img2img.
    """

    def __init__(
        self,
        model_name: str = "runwayml/stable-diffusion-v1-5",
        output_dir: str = "./output",
        strength: float = 0.6
    ):
        self.model_name = model_name
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        self.strength = strength

        print(f"  Loading {model_name}...")
        self.pipe = AutoPipelineForImage2Image.from_pretrained(
            model_name,
            torch_dtype=torch.float16
        )
        self.pipe.to("mps")
        print(f"  Model loaded!")

        self.last_generated_path = None

    def blend_images(self, img1_path: str, img2_path: str) -> Image.Image:
        """Blend two images together."""
        img1 = Image.open(img1_path).convert("RGB")
        img2 = Image.open(img2_path).convert("RGB")

        w = min(img1.width, img2.width)
        h = min(img1.height, img2.height)

        img1 = img1.resize((w, h))
        img2 = img2.resize((w, h))

        return Image.blend(img1, img2, alpha=0.5)

    def generate(self, camera_image_path: str) -> str:
        """Generate from camera + previous output."""
        if self.last_generated_path is None or not Path(self.last_generated_path).exists():
            print("  First generation - using camera image only")
            init_image = load_image(camera_image_path)
        else:
            print(f"  Blending camera image with previous output...")
            init_image = self.blend_images(camera_image_path, self.last_generated_path)

        init_image = init_image.resize((512, 512))

        print(f"  Generating with strength={self.strength}...")

        result = self.pipe(
            prompt="",  # No text!
            image=init_image,
            strength=self.strength,
            guidance_scale=0.0,  # No guidance
            num_inference_steps=20
        ).images[0]

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = self.output_dir / f"generated_{timestamp}.jpg"
        result.save(output_path, quality=95)

        self.last_generated_path = str(output_path)

        return str(output_path)
