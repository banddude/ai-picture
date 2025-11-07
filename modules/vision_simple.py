"""
Simple vision module - just describe what's in the images.
No emotion analysis, no structured data, just raw descriptions.
"""

import base64
import requests
from typing import Optional


class SimpleVision:
    """
    Uses Moondream to describe images with no prompt.
    Just tells us what it sees.
    """

    def __init__(
        self,
        model: str = "moondream",
        ollama_host: str = "http://localhost:11434"
    ):
        self.model = model
        self.ollama_host = ollama_host

    def _encode_image(self, image_path: str) -> str:
        """Encode image to base64."""
        with open(image_path, "rb") as f:
            return base64.b64encode(f.read()).decode("utf-8")

    def describe_image(self, image_path: str) -> str:
        """
        Ask Moondream to describe a single image.
        No specific prompt, just "what do you see?"

        Args:
            image_path: Path to image file

        Returns:
            Description text from Moondream
        """
        image_data = self._encode_image(image_path)

        payload = {
            "model": self.model,
            "prompt": "Describe this image in 5 words or less",
            "images": [image_data],
            "stream": False
        }

        try:
            response = requests.post(
                f"{self.ollama_host}/api/generate",
                json=payload,
                timeout=60
            )
            response.raise_for_status()
            result = response.json()
            return result["response"].strip()

        except Exception as e:
            print(f"  Error calling Moondream: {e}")
            return "Unable to analyze image"

    def describe_two_images(self, camera_image: str, previous_output: str) -> str:
        """
        Ask Moondream to describe what it sees when looking at both images.

        Args:
            camera_image: Path to newly captured camera image
            previous_output: Path to previously generated image

        Returns:
            Combined description from Moondream
        """
        camera_data = self._encode_image(camera_image)
        previous_data = self._encode_image(previous_output)

        payload = {
            "model": self.model,
            "prompt": "Describe what you see in these two images. What are the similarities and differences?",
            "images": [camera_data, previous_data],
            "stream": False
        }

        try:
            response = requests.post(
                f"{self.ollama_host}/api/generate",
                json=payload,
                timeout=60
            )
            response.raise_for_status()
            result = response.json()
            return result["response"].strip()

        except Exception as e:
            print(f"  Error calling Moondream: {e}")
            # Fallback: just describe the camera image
            return self.describe_image(camera_image)
