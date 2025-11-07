"""
Cumulative prompt generation for normal/realistic AI art.
Builds on emotional context to create evolving coherent prompts.
"""

import random
from typing import Dict, Any, List
from .context import EmotionalContext


class NormalPromptGenerator:
    """
    Generates normal, coherent image prompts based on
    cumulative emotional context. Builds a narrative over time.
    """

    def __init__(self, context: EmotionalContext):
        self.context = context

        # Normal subjects and scenes
        self.subjects = [
            "a person", "a figure", "someone", "a silhouette",
            "a portrait", "a face", "hands", "eyes"
        ]

        self.settings = [
            "in a room", "by a window", "in nature", "at sunset",
            "in the rain", "under trees", "near water", "in shadows",
            "at dawn", "in a field", "on a street", "in a garden"
        ]

        self.lighting = [
            "soft golden light", "dramatic shadows", "diffused lighting",
            "warm glow", "cool tones", "natural light", "backlit",
            "moody lighting", "bright sunlight", "gentle illumination"
        ]

        self.styles = [
            "cinematic photography", "portrait photography", "fine art photography",
            "impressionist painting", "oil painting", "watercolor",
            "pencil sketch", "digital art", "realistic art"
        ]

    def generate_prompt(self, current_emotion: Dict[str, Any]) -> str:
        """
        Generate a normal prompt based on current emotion and context history.

        Args:
            current_emotion: Current emotional data from vision analysis

        Returns:
            Coherent image generation prompt
        """
        mood = current_emotion.get("mood", "neutral")
        energy = current_emotion.get("energy", "neutral")
        atmosphere = current_emotion.get("atmosphere", "neutral")

        # Get emotional trajectory
        recent_emotions = self.context.get_recent_emotions(3)

        # Build prompt parts
        prompt_parts = []

        # 1. Subject
        subject = random.choice(self.subjects)

        # 2. Mood-based descriptor
        mood_descriptors = {
            "peaceful": "calm and serene",
            "tense": "contemplative and intense",
            "melancholic": "thoughtful and melancholic",
            "eerie": "mysterious and atmospheric",
            "joyful": "bright and uplifting",
            "chaotic": "dynamic and energetic",
            "mysterious": "enigmatic and intriguing",
            "neutral": "quiet and still"
        }

        descriptor = mood_descriptors.get(mood, "contemplative")

        # 3. Setting
        setting = random.choice(self.settings)

        # 4. Lighting based on atmosphere
        atmosphere_lighting = {
            "warm": ["soft golden light", "warm glow", "gentle illumination"],
            "cold": ["cool tones", "dramatic shadows", "moody lighting"],
            "chaotic": ["dramatic shadows", "contrasting light"],
            "serene": ["diffused lighting", "natural light", "soft light"],
            "oppressive": ["dark shadows", "low light", "heavy atmosphere"],
            "open": ["bright sunlight", "airy lighting", "open sky"],
            "neutral": ["natural light", "even lighting"]
        }

        lighting_options = atmosphere_lighting.get(atmosphere, self.lighting)
        lighting = random.choice(lighting_options)

        # 5. Build on previous context if available
        if len(recent_emotions) >= 2:
            prev_mood = recent_emotions[-2].get("mood", "neutral")
            if prev_mood != mood:
                transition = f"transitioning from {prev_mood} to {mood}"
                prompt_parts.append(f"{subject}, {descriptor}, {transition}")
            else:
                prompt_parts.append(f"{subject}, {descriptor}")
        else:
            prompt_parts.append(f"{subject}, {descriptor}")

        # Add setting and lighting
        prompt_parts.append(f"{setting}, {lighting}")

        # 6. Style
        style = random.choice(self.styles)

        # Combine
        full_prompt = ", ".join(prompt_parts)
        full_prompt += f", {style}, highly detailed, professional quality"

        return full_prompt
