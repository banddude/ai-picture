"""
Motion detection simulation and camera capture.
In production, this would interface with PIR sensor and Pi Camera.
"""

import time
import os
from datetime import datetime, timedelta
from typing import Optional
from pathlib import Path


class MotionDetector:
    """
    Simulates motion detection with cooldown period.
    In production, would interface with actual PIR sensor.
    """

    def __init__(self, cooldown_seconds: int = 30):
        self.cooldown_seconds = cooldown_seconds
        self.last_trigger_time: Optional[datetime] = None

    def is_cooldown_active(self) -> bool:
        """Check if we're still in cooldown period."""
        if self.last_trigger_time is None:
            return False

        elapsed = datetime.now() - self.last_trigger_time
        return elapsed < timedelta(seconds=self.cooldown_seconds)

    def can_trigger(self) -> bool:
        """Check if motion can trigger a new capture."""
        return not self.is_cooldown_active()

    def trigger(self):
        """Mark motion as detected, starting cooldown."""
        self.last_trigger_time = datetime.now()
        remaining = self.cooldown_seconds
        print(f"Motion detected! Cooldown started: {remaining}s")

    def get_remaining_cooldown(self) -> int:
        """Get remaining cooldown time in seconds."""
        if not self.is_cooldown_active():
            return 0

        elapsed = (datetime.now() - self.last_trigger_time).total_seconds()
        return max(0, int(self.cooldown_seconds - elapsed))


class CameraSimulator:
    """
    Simulates camera capture.
    In production, would interface with Pi Camera module.
    """

    def __init__(self, test_images_dir: Optional[str] = None):
        self.test_images_dir = test_images_dir
        self.capture_count = 0

    def capture(self, output_path: Optional[str] = None) -> str:
        """
        Simulate capturing an image.

        In test mode (test_images_dir provided): cycles through test images
        In production mode: would capture from actual camera

        Args:
            output_path: Optional path to save captured image

        Returns:
            Path to captured image
        """
        self.capture_count += 1

        if self.test_images_dir:
            # Test mode: use provided test images
            return self._get_test_image()
        else:
            # Production mode placeholder
            return self._capture_from_camera(output_path)

    def _get_test_image(self) -> str:
        """Get a test image from the test directory."""
        if not os.path.exists(self.test_images_dir):
            raise FileNotFoundError(f"Test images directory not found: {self.test_images_dir}")

        # Get all image files
        image_extensions = {'.jpg', '.jpeg', '.png', '.gif', '.bmp'}
        image_files = [
            f for f in os.listdir(self.test_images_dir)
            if Path(f).suffix.lower() in image_extensions
        ]

        if not image_files:
            raise FileNotFoundError(f"No images found in {self.test_images_dir}")

        # Cycle through images
        index = (self.capture_count - 1) % len(image_files)
        image_path = os.path.join(self.test_images_dir, image_files[index])

        print(f"Using test image: {image_files[index]}")
        return image_path

    def _capture_from_camera(self, output_path: Optional[str] = None) -> str:
        """
        Capture from actual camera (production mode).
        This is a placeholder for actual Pi Camera implementation.
        """
        if output_path is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = f"captures/capture_{timestamp}.jpg"

        # Ensure directory exists
        os.makedirs(os.path.dirname(output_path), exist_ok=True)

        # TODO: Implement actual camera capture
        # Example using picamera2:
        # from picamera2 import Picamera2
        # camera = Picamera2()
        # camera.start()
        # camera.capture_file(output_path)
        # camera.stop()

        print(f"[PLACEHOLDER] Would capture image to: {output_path}")
        print("Note: Actual camera capture not implemented yet.")
        print("For testing, use --test flag with test_images directory")

        return output_path


class MotionTrigger:
    """
    Combines motion detection and camera capture.
    Main interface for the motion-triggered capture system.
    """

    def __init__(self, cooldown_seconds: int = 30, test_images_dir: Optional[str] = None):
        self.motion = MotionDetector(cooldown_seconds)
        self.camera = CameraSimulator(test_images_dir)

    def check_and_capture(self) -> Optional[str]:
        """
        Check for motion and capture if possible.

        Returns:
            Path to captured image if motion detected and cooldown expired,
            None otherwise
        """
        if self.motion.can_trigger():
            self.motion.trigger()
            image_path = self.camera.capture()
            return image_path
        else:
            remaining = self.motion.get_remaining_cooldown()
            if remaining > 0:
                print(f"Cooldown active: {remaining}s remaining")
            return None

    def simulate_motion_event(self) -> Optional[str]:
        """
        Manually trigger a motion event (for testing).

        Returns:
            Path to captured image if cooldown allows, None otherwise
        """
        return self.check_and_capture()
