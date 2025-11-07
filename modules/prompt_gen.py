"""
Cumulative prompt generation for bizarre AI art.
Builds on emotional context to create increasingly surreal prompts.
"""

import random
from typing import Dict, Any, List
from .context import EmotionalContext


class BizarrePromptGenerator:
    """
    Generates increasingly weird and surreal image prompts based on
    cumulative emotional context.
    """

    def __init__(self, context: EmotionalContext):
        self.context = context

        # Building blocks for surreal imagery
        self.surreal_objects = [
            "melting clocks", "floating eyeballs", "impossible geometry",
            "crystalline moths", "breathing walls", "inverted shadows",
            "liquid mirrors", "geometric storms", "sentient fog",
            "fractal flowers", "temporal echoes", "gravity wells",
            "dream residue", "memory fragments", "thought spirals",
            "emotion crystals", "frozen screams", "liquid light",
            "dimensional tears", "recursive doorways", "paradox boxes"
        ]

        self.surreal_actions = [
            "dissolving into", "emerging from", "transforming into",
            "fragmenting across", "bleeding into", "crystallizing around",
            "orbiting", "consuming", "reflecting", "distorting",
            "echoing through", "warping", "folding into", "unraveling"
        ]

        self.surreal_spaces = [
            "endless corridors", "inverted landscapes", "liminal voids",
            "fractal dimensions", "impossible rooms", "recursive gardens",
            "emotional wastelands", "memory palaces", "temporal crossroads",
            "dream architectures", "conscious emptiness", "folded realities"
        ]

        self.style_modifiers = [
            "in the style of a fever dream",
            "rendered in emotional static",
            "captured through broken time",
            "painted with impossible colors",
            "sculpted from pure feeling",
            "woven from contradictions",
            "expressed as visual paradox",
            "manifested through sensory confusion",
            "composed of layered realities",
            "distilled from unconscious thought"
        ]

    def generate_prompt(self, current_emotion: Dict[str, Any]) -> str:
        """
        Generate a bizarre prompt based on current emotion and context history.

        Args:
            current_emotion: Current emotional data from vision analysis

        Returns:
            Surreal image generation prompt
        """
        mood = current_emotion.get("mood", "neutral")
        energy = current_emotion.get("energy", "neutral")
        atmosphere = current_emotion.get("atmosphere", "neutral")

        weirdness = self.context.get_weirdness_level()
        theme = self.context.get_theme()

        # Get emotional trajectory
        recent_emotions = self.context.get_recent_emotions(3)
        emotional_arc = " → ".join([e.get("mood", "?") for e in recent_emotions])

        # Build prompt in layers
        prompt_parts = []

        # 1. Core concept (influenced by current mood and theme)
        core_concept = self._generate_core_concept(mood, theme, weirdness)
        prompt_parts.append(core_concept)

        # 2. Emotional transformation (based on trajectory)
        if len(recent_emotions) >= 2:
            transformation = self._generate_transformation(recent_emotions, weirdness)
            prompt_parts.append(transformation)

        # 3. Environmental context (atmosphere-based)
        environment = self._generate_environment(atmosphere, energy, weirdness)
        prompt_parts.append(environment)

        # 4. Style modifier (increases with weirdness)
        if weirdness >= 3:
            style = random.choice(self.style_modifiers)
            prompt_parts.append(style)

        # 5. Weirdness amplification
        if weirdness >= 6:
            amplification = self._generate_weirdness_amplification(weirdness)
            prompt_parts.append(amplification)

        # Combine all parts
        full_prompt = ", ".join(prompt_parts)

        # Add artistic quality instructions
        quality_suffix = " | surreal art, dreamlike, bizarre, emotionally evocative, highly detailed"
        full_prompt += quality_suffix

        return full_prompt

    def _generate_core_concept(self, mood: str, theme: str, weirdness: float) -> str:
        """Generate the central surreal concept."""
        obj = random.choice(self.surreal_objects)
        action = random.choice(self.surreal_actions)

        # Mood-specific modifiers
        mood_modifiers = {
            "peaceful": "gently",
            "tense": "violently",
            "melancholic": "slowly",
            "eerie": "unnaturally",
            "joyful": "exuberantly",
            "chaotic": "frantically",
            "mysterious": "enigmatically",
            "neutral": "inexplicably"
        }

        modifier = mood_modifiers.get(mood, "strangely")

        # Incorporate theme
        theme_object = self._theme_to_object(theme)

        if weirdness < 4:
            return f"{obj} {modifier} {action} {theme_object}"
        else:
            # More complex at higher weirdness
            obj2 = random.choice(self.surreal_objects)
            return f"{obj} and {obj2} {modifier} {action} {theme_object}"

    def _generate_transformation(self, recent_emotions: List[Dict], weirdness: float) -> str:
        """Generate transformation based on emotional trajectory."""
        if len(recent_emotions) < 2:
            return ""

        prev_mood = recent_emotions[-2].get("mood", "unknown")
        curr_mood = recent_emotions[-1].get("mood", "unknown")

        transformation_templates = [
            f"transitioning from {prev_mood} to {curr_mood}",
            f"the memory of {prev_mood} haunting the arrival of {curr_mood}",
            f"{prev_mood} dissolving into {curr_mood}",
            f"caught between {prev_mood} and {curr_mood}"
        ]

        return random.choice(transformation_templates)

    def _generate_environment(self, atmosphere: str, energy: str, weirdness: float) -> str:
        """Generate environmental context."""
        space = random.choice(self.surreal_spaces)

        # Energy modifiers
        energy_modifiers = {
            "high": "pulsating",
            "low": "still",
            "neutral": "suspended"
        }

        energy_mod = energy_modifiers.get(energy, "existing")

        # Atmosphere modifiers
        atmosphere_desc = {
            "warm": "suffused with warmth",
            "cold": "frozen in time",
            "chaotic": "fragmenting into chaos",
            "serene": "harmoniously balanced",
            "oppressive": "weighted with presence",
            "open": "infinitely expanding",
            "neutral": "existing in limbo"
        }

        atmo_desc = atmosphere_desc.get(atmosphere, "ambiguously present")

        return f"within {space}, {energy_mod}, {atmo_desc}"

    def _generate_weirdness_amplification(self, weirdness: float) -> str:
        """Add extra weirdness at high levels."""
        amplifications = [
            "reality bending at the edges",
            "causality flowing backwards",
            "dimensions folding in on themselves",
            "time moving in multiple directions",
            "space contradicting itself",
            "logic becoming optional",
            "physics negotiable",
            "existence questioning itself"
        ]

        num_amplifications = min(3, int((weirdness - 6) / 2) + 1)
        selected = random.sample(amplifications, num_amplifications)

        return ", ".join(selected)

    def _theme_to_object(self, theme: str) -> str:
        """Convert theme to surreal object."""
        theme_mappings = {
            "awakening": "consciousness emerging from void",
            "transformation": "metamorphosis in progress",
            "decay": "entropy crystallized",
            "rebirth": "phoenix made of memories",
            "isolation": "loneliness given form",
            "connection": "empathy made tangible",
            "chaos": "disorder achieving sentience",
            "order": "structure becoming fluid"
        }

        return theme_mappings.get(theme, "the unknowable")

    def evolve_theme(self, emotional_trajectory: List[str]) -> str:
        """
        Determine new theme based on emotional patterns.

        Args:
            emotional_trajectory: Recent sequence of moods

        Returns:
            New theme string
        """
        if not emotional_trajectory:
            return "awakening"

        # Analyze patterns
        unique_moods = set(emotional_trajectory)

        # Theme transition logic
        if len(unique_moods) == 1:
            # Stagnation
            return "isolation"
        elif len(unique_moods) > 3:
            # High variation
            return "chaos"
        elif "peaceful" in emotional_trajectory and "tense" in emotional_trajectory:
            # Conflict
            return "transformation"
        elif "melancholic" in emotional_trajectory:
            # Sadness
            return "decay"
        elif "joyful" in emotional_trajectory:
            # Happiness
            return "rebirth"
        else:
            # Default progression
            themes = ["awakening", "transformation", "chaos", "order", "decay", "rebirth"]
            current_theme = self.context.get_theme()
            try:
                current_index = themes.index(current_theme)
                next_index = (current_index + 1) % len(themes)
                return themes[next_index]
            except ValueError:
                return "transformation"


class PromptAnalyzer:
    """Analyzes and logs prompt generation patterns."""

    @staticmethod
    def analyze_prompt_complexity(prompt: str) -> Dict[str, Any]:
        """
        Analyze generated prompt complexity.

        Returns metrics about the prompt structure.
        """
        parts = prompt.split(",")
        words = prompt.split()

        return {
            "num_parts": len(parts),
            "num_words": len(words),
            "avg_words_per_part": len(words) / max(1, len(parts)),
            "contains_style_modifier": "style of" in prompt.lower(),
            "contains_transformation": any(word in prompt.lower() for word in ["transitioning", "dissolving", "transforming"]),
        }
