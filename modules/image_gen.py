"""
Image generation interface.
Supports multiple backends for local image generation.
"""

import os
import requests
from datetime import datetime
from typing import Optional, Dict, Any
from pathlib import Path


class ImageGenerator:
    """
    Abstract base class for image generation.
    """

    def generate(self, prompt: str, output_path: Optional[str] = None) -> str:
        """
        Generate image from prompt.

        Args:
            prompt: Text prompt for image generation
            output_path: Optional path to save image

        Returns:
            Path to generated image
        """
        raise NotImplementedError


class StableDiffusionAPI(ImageGenerator):
    """
    Interface to Stable Diffusion via Automatic1111 API or similar.
    Requires stable-diffusion-webui running with --api flag.
    """

    def __init__(
        self,
        api_url: str = "http://localhost:7860",
        width: int = 512,
        height: int = 512,
        steps: int = 20
    ):
        self.api_url = api_url
        self.txt2img_endpoint = f"{api_url}/sdapi/v1/txt2img"
        self.width = width
        self.height = height
        self.steps = steps

    def generate(self, prompt: str, output_path: Optional[str] = None) -> str:
        """Generate image using Stable Diffusion API."""
        if output_path is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = f"output/generated_{timestamp}.png"

        # Ensure output directory exists
        os.makedirs(os.path.dirname(output_path), exist_ok=True)

        # Prepare API request
        payload = {
            "prompt": prompt,
            "negative_prompt": "ugly, blurry, low quality, distorted",
            "steps": self.steps,
            "width": self.width,
            "height": self.height,
            "cfg_scale": 7.5,
            "sampler_name": "Euler a"
        }

        try:
            print(f"Generating image with prompt: {prompt[:100]}...")
            response = requests.post(self.txt2img_endpoint, json=payload, timeout=120)
            response.raise_for_status()

            result = response.json()
            images = result.get("images", [])

            if not images:
                raise ValueError("No images returned from API")

            # Save image (API returns base64)
            import base64
            image_data = base64.b64decode(images[0])
            with open(output_path, 'wb') as f:
                f.write(image_data)

            print(f"Image saved to: {output_path}")
            return output_path

        except requests.exceptions.RequestException as e:
            print(f"Error calling Stable Diffusion API: {e}")
            print("Make sure stable-diffusion-webui is running with --api flag")
            raise


class DiffusersGenerator(ImageGenerator):
    """
    Direct generation using Hugging Face Diffusers library.
    More portable than API approach but requires local models.
    """

    def __init__(
        self,
        model_name: str = "segmind/tiny-sd",
        width: int = 200,
        height: int = 200,
        steps: int = 25,
        device: str = "cpu"
    ):
        self.model_name = model_name
        self.width = width
        self.height = height
        self.steps = steps
        self.device = device
        self.pipe = None

    def _load_model(self):
        """Lazy load the diffusion model."""
        if self.pipe is not None:
            return

        try:
            from diffusers import StableDiffusionPipeline
            import torch

            print(f"Loading model: {self.model_name} (this may take a while)...")

            # Use appropriate dtype based on device
            if self.device == "cpu":
                dtype = torch.float32
            else:
                dtype = torch.float16

            self.pipe = StableDiffusionPipeline.from_pretrained(
                self.model_name,
                torch_dtype=dtype,
                safety_checker=None  # Disable for speed
            )
            self.pipe = self.pipe.to(self.device)

            # Enable memory optimizations for CPU/low-memory devices
            if self.device == "cpu":
                self.pipe.enable_attention_slicing()

            print("Model loaded successfully!")

        except ImportError:
            print("Error: diffusers library not installed")
            print("Install with: pip install diffusers torch transformers accelerate")
            raise

    def generate(self, prompt: str, output_path: Optional[str] = None) -> str:
        """Generate image using Diffusers library."""
        self._load_model()

        if output_path is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = f"output/generated_{timestamp}.png"

        # Ensure output directory exists
        os.makedirs(os.path.dirname(output_path), exist_ok=True)

        try:
            print(f"Generating image (this may take 30-60 seconds on CPU)...")
            print(f"Prompt: {prompt[:100]}...")

            image = self.pipe(
                prompt,
                num_inference_steps=self.steps,
                width=self.width,
                height=self.height,
                negative_prompt="ugly, blurry, low quality, distorted"
            ).images[0]

            image.save(output_path)
            print(f"Image saved to: {output_path}")
            return output_path

        except Exception as e:
            print(f"Error generating image: {e}")
            raise


class MockImageGenerator(ImageGenerator):
    """
    Mock generator for testing without actual image generation.
    Creates a simple colored rectangle with text overlay.
    """

    def __init__(self, width: int = 512, height: int = 512):
        self.width = width
        self.height = height
        self.generation_count = 0

    def generate(self, prompt: str, output_path: Optional[str] = None) -> str:
        """Generate mock image (colored rectangle)."""
        try:
            from PIL import Image, ImageDraw, ImageFont
        except ImportError:
            print("Error: Pillow not installed")
            print("Install with: pip install pillow")
            raise

        self.generation_count += 1

        if output_path is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = f"output/generated_{timestamp}.png"

        # Ensure output directory exists
        os.makedirs(os.path.dirname(output_path), exist_ok=True)

        # Create colored image
        colors = [
            (138, 43, 226),   # Purple
            (255, 69, 0),     # Red-Orange
            (0, 191, 255),    # Deep Sky Blue
            (255, 215, 0),    # Gold
            (50, 205, 50),    # Lime Green
        ]
        color = colors[self.generation_count % len(colors)]

        img = Image.new('RGB', (self.width, self.height), color=color)
        draw = ImageDraw.Draw(img)

        # Add text
        try:
            # Try to use a nice font if available
            font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 24)
        except:
            # Fallback to default
            font = ImageFont.load_default()

        # Truncate prompt for display
        display_text = f"Mock #{self.generation_count}\n{prompt[:60]}..."

        # Draw text with shadow for readability
        text_bbox = draw.textbbox((0, 0), display_text, font=font)
        text_width = text_bbox[2] - text_bbox[0]
        text_height = text_bbox[3] - text_bbox[1]
        text_x = (self.width - text_width) // 2
        text_y = (self.height - text_height) // 2

        # Shadow
        draw.multiline_text((text_x + 2, text_y + 2), display_text, fill=(0, 0, 0), font=font, align="center")
        # Main text
        draw.multiline_text((text_x, text_y), display_text, fill=(255, 255, 255), font=font, align="center")

        img.save(output_path)
        print(f"Mock image saved to: {output_path}")
        return output_path


def create_generator(backend: str = "mock", **kwargs) -> ImageGenerator:
    """
    Factory function to create appropriate image generator.

    Args:
        backend: One of "mock", "api", "diffusers"
        **kwargs: Additional arguments passed to generator

    Returns:
        ImageGenerator instance
    """
    backends = {
        "mock": MockImageGenerator,
        "api": StableDiffusionAPI,
        "diffusers": DiffusersGenerator
    }

    if backend not in backends:
        raise ValueError(f"Unknown backend: {backend}. Choose from: {list(backends.keys())}")

    generator_class = backends[backend]
    return generator_class(**kwargs)
