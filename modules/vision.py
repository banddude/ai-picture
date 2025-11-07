"""
Vision and emotion detection using Moondream model.
Analyzes images to extract emotional content and mood.
"""

import os
import base64
from typing import Dict, Any, Optional
import requests


class EmotionDetector:
    """
    Analyzes images using Moondream vision model to detect emotional content.
    """

    def __init__(
        self,
        model: str = "moondream",
        ollama_host: str = "http://localhost:11434"
    ):
        self.model = model
        self.ollama_host = ollama_host
        self.api_url = f"{ollama_host}/api/generate"

    def _encode_image(self, image_path: str) -> str:
        """Encode image to base64 for API."""
        with open(image_path, 'rb') as f:
            return base64.b64encode(f.read()).decode('utf-8')

    def analyze_image(self, image_path: str) -> Dict[str, Any]:
        """
        Analyze an image to extract emotional content.

        Args:
            image_path: Path to image file

        Returns:
            Dict with:
                - mood: str (primary emotional tone)
                - energy: str (high/low/neutral)
                - atmosphere: str (environmental feeling)
                - raw_description: str (full model output)
                - objects: list (detected objects/subjects)
        """
        if not os.path.exists(image_path):
            raise FileNotFoundError(f"Image not found: {image_path}")

        # Encode image
        image_base64 = self._encode_image(image_path)

        # Craft prompt for emotional interpretation
        prompt = """Analyze this image and describe its emotional qualities.

Focus on:
1. The overall mood or feeling (e.g., peaceful, tense, joyful, melancholic, eerie)
2. The energy level (high, low, neutral)
3. The atmosphere (warm, cold, chaotic, serene, oppressive, open)
4. Any subjects or objects present

Be concise but evocative. Describe what you sense emotionally, not just what you see literally."""

        # Call Ollama API
        try:
            response = requests.post(
                self.api_url,
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "images": [image_base64],
                    "stream": False
                },
                timeout=30
            )
            response.raise_for_status()
            result = response.json()
            raw_description = result.get("response", "")

        except requests.exceptions.RequestException as e:
            print(f"Error calling Ollama API: {e}")
            # Return placeholder for development
            raw_description = "Analysis unavailable. Using placeholder emotional data."

        # Parse the response to extract structured emotion data
        emotion_data = self._parse_emotion_response(raw_description)
        emotion_data["raw_description"] = raw_description

        return emotion_data

    def _parse_emotion_response(self, response: str) -> Dict[str, Any]:
        """
        Parse vision model response to extract structured emotion data.

        This uses simple keyword matching. Could be improved with
        a second LLM pass for more reliable extraction.
        """
        response_lower = response.lower()

        # Detect mood
        mood_keywords = {
            "peaceful": ["peaceful", "calm", "tranquil", "serene"],
            "tense": ["tense", "anxious", "nervous", "uneasy"],
            "joyful": ["joyful", "happy", "cheerful", "bright"],
            "melancholic": ["melancholic", "sad", "gloomy", "somber"],
            "eerie": ["eerie", "unsettling", "strange", "uncanny"],
            "chaotic": ["chaotic", "frantic", "overwhelming"],
            "mysterious": ["mysterious", "enigmatic", "cryptic"],
        }

        detected_mood = "neutral"
        for mood, keywords in mood_keywords.items():
            if any(kw in response_lower for kw in keywords):
                detected_mood = mood
                break

        # Detect energy
        energy = "neutral"
        if any(word in response_lower for word in ["energetic", "dynamic", "vibrant", "intense"]):
            energy = "high"
        elif any(word in response_lower for word in ["calm", "still", "quiet", "subdued", "low"]):
            energy = "low"

        # Detect atmosphere
        atmosphere_keywords = {
            "warm": ["warm", "cozy", "inviting"],
            "cold": ["cold", "harsh", "sterile"],
            "chaotic": ["chaotic", "cluttered", "disorderly"],
            "serene": ["serene", "peaceful", "harmonious"],
            "oppressive": ["oppressive", "heavy", "dense"],
            "open": ["open", "spacious", "airy"],
        }

        detected_atmosphere = "neutral"
        for atmo, keywords in atmosphere_keywords.items():
            if any(kw in response_lower for kw in keywords):
                detected_atmosphere = atmo
                break

        # Extract objects/subjects (simple approach)
        # In a better implementation, use explicit object detection
        objects = []
        common_subjects = ["person", "people", "face", "animal", "building", "nature", "sky", "water"]
        for subject in common_subjects:
            if subject in response_lower:
                objects.append(subject)

        return {
            "mood": detected_mood,
            "energy": energy,
            "atmosphere": detected_atmosphere,
            "objects": objects
        }

    def get_emotional_interpretation(self, image_path: str) -> str:
        """
        Get a concise emotional interpretation of an image.

        Returns:
            Single sentence emotional summary
        """
        emotion_data = self.analyze_image(image_path)

        mood = emotion_data["mood"]
        energy = emotion_data["energy"]
        atmosphere = emotion_data["atmosphere"]

        return f"A {energy}-energy scene with a {mood} mood and {atmosphere} atmosphere."


# For testing without Ollama running
class MockEmotionDetector(EmotionDetector):
    """Mock detector for testing without Ollama."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.call_count = 0

    def analyze_image(self, image_path: str) -> Dict[str, Any]:
        """Return mock emotional data."""
        self.call_count += 1

        # Cycle through different moods for testing
        moods = ["peaceful", "tense", "melancholic", "eerie", "joyful"]
        energies = ["low", "high", "neutral"]
        atmospheres = ["warm", "cold", "chaotic", "serene"]

        mood = moods[self.call_count % len(moods)]
        energy = energies[self.call_count % len(energies)]
        atmosphere = atmospheres[self.call_count % len(atmospheres)]

        return {
            "mood": mood,
            "energy": energy,
            "atmosphere": atmosphere,
            "objects": ["unknown"],
            "raw_description": f"Mock analysis {self.call_count}: {mood} scene with {energy} energy."
        }
