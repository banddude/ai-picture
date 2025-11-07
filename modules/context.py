"""
Context persistence for cumulative emotional narrative.
Stores emotional history and evolving themes.
"""

import json
import os
from datetime import datetime
from typing import List, Dict, Any, Optional


class EmotionalContext:
    """Manages the cumulative emotional narrative across image generations."""

    def __init__(self, context_file: str = "context.json"):
        self.context_file = context_file
        self.data = self._load_context()

    def _load_context(self) -> Dict[str, Any]:
        """Load existing context or create new one."""
        if os.path.exists(self.context_file):
            try:
                with open(self.context_file, 'r') as f:
                    return json.load(f)
            except json.JSONDecodeError:
                print(f"Warning: Could not parse {self.context_file}, starting fresh")

        return {
            "history": [],
            "current_theme": "awakening",
            "weirdness_level": 1,
            "generation_count": 0,
            "emotional_trajectory": [],
            "last_updated": None
        }

    def _save_context(self):
        """Persist context to disk."""
        self.data["last_updated"] = datetime.now().isoformat()
        with open(self.context_file, 'w') as f:
            json.dump(self.data, f, indent=2)

    def add_emotion(self, emotion_data: Dict[str, Any]):
        """
        Add a new emotional observation to the history.

        Args:
            emotion_data: Dict containing:
                - mood: str (e.g., "peaceful", "tense", "melancholic")
                - energy: str (e.g., "high", "low", "neutral")
                - atmosphere: str (e.g., "warm", "cold", "chaotic")
                - raw_description: str (full vision model output)
        """
        entry = {
            "timestamp": datetime.now().isoformat(),
            **emotion_data
        }

        self.data["history"].append(entry)
        self.data["generation_count"] += 1

        # Keep only last 20 entries to prevent unbounded growth
        if len(self.data["history"]) > 20:
            self.data["history"] = self.data["history"][-20:]

        # Update emotional trajectory (simplified mood tracking)
        self.data["emotional_trajectory"].append(emotion_data.get("mood", "unknown"))
        if len(self.data["emotional_trajectory"]) > 10:
            self.data["emotional_trajectory"] = self.data["emotional_trajectory"][-10:]

        self._save_context()

    def update_theme(self, new_theme: str):
        """Update the current evolving theme based on emotional patterns."""
        self.data["current_theme"] = new_theme
        self._save_context()

    def increase_weirdness(self):
        """Gradually increase weirdness level (caps at 10)."""
        self.data["weirdness_level"] = min(10, self.data["weirdness_level"] + 0.5)
        self._save_context()

    def get_recent_emotions(self, count: int = 5) -> List[Dict[str, Any]]:
        """Get the N most recent emotional entries."""
        return self.data["history"][-count:]

    def get_emotional_summary(self) -> str:
        """Generate a text summary of the emotional journey."""
        if not self.data["history"]:
            return "No emotional history yet. The AI awakens for the first time."

        recent = self.get_recent_emotions(5)
        moods = [e.get("mood", "unknown") for e in recent]

        trajectory = self.data["emotional_trajectory"][-5:]

        summary = f"Current theme: {self.data['current_theme']}. "
        summary += f"Recent emotional journey: {' → '.join(trajectory)}. "
        summary += f"Weirdness level: {self.data['weirdness_level']}/10. "
        summary += f"Total observations: {self.data['generation_count']}."

        return summary

    def get_theme(self) -> str:
        """Get current theme."""
        return self.data["current_theme"]

    def get_weirdness_level(self) -> float:
        """Get current weirdness level."""
        return self.data["weirdness_level"]

    def reset(self):
        """Reset all context (useful for testing)."""
        self.data = {
            "history": [],
            "current_theme": "awakening",
            "weirdness_level": 1,
            "generation_count": 0,
            "emotional_trajectory": [],
            "last_updated": None
        }
        self._save_context()
