#!/usr/bin/env python3
"""
AI Picture Frame - UI Version

Shows a window that displays generated images as they're created.
"""

import argparse
import os
import threading
import time
from pathlib import Path
from datetime import datetime
import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk

from modules.motion import MotionTrigger
from modules.vision_simple import SimpleVision
from modules.image_gen import create_generator


class PictureFrameUI:
    """Simple UI for the AI Picture Frame."""

    def __init__(self, root):
        self.root = root
        self.root.title("AI Picture Frame")
        self.root.geometry("800x900")
        self.root.configure(bg='black')

        # Status label at top
        self.status_label = tk.Label(
            root,
            text="Initializing...",
            font=("Arial", 14),
            fg="white",
            bg="black"
        )
        self.status_label.pack(pady=10)

        # Image display
        self.image_label = tk.Label(root, bg="black")
        self.image_label.pack(expand=True, fill=tk.BOTH, padx=20, pady=20)

        # Description text
        self.desc_text = tk.Text(
            root,
            height=4,
            font=("Arial", 10),
            bg="#222",
            fg="white",
            wrap=tk.WORD
        )
        self.desc_text.pack(fill=tk.X, padx=20, pady=10)

        # Control buttons
        button_frame = tk.Frame(root, bg="black")
        button_frame.pack(pady=10)

        self.start_btn = tk.Button(
            button_frame,
            text="Start",
            command=self.start_generation,
            font=("Arial", 12),
            width=10
        )
        self.start_btn.pack(side=tk.LEFT, padx=5)

        self.stop_btn = tk.Button(
            button_frame,
            text="Stop",
            command=self.stop_generation,
            font=("Arial", 12),
            width=10,
            state=tk.DISABLED
        )
        self.stop_btn.pack(side=tk.LEFT, padx=5)

        # State
        self.running = False
        self.thread = None
        self.motion_trigger = None
        self.vision = None
        self.image_generator = None
        self.previous_output = None

    def update_status(self, text):
        """Update status label."""
        self.status_label.config(text=text)

    def update_image(self, image_path):
        """Display an image."""
        try:
            img = Image.open(image_path)
            # Resize to fit window while maintaining aspect ratio
            img.thumbnail((760, 600), Image.Resampling.LANCZOS)
            photo = ImageTk.PhotoImage(img)
            self.image_label.config(image=photo)
            self.image_label.image = photo  # Keep reference
        except Exception as e:
            print(f"Error displaying image: {e}")

    def update_description(self, text):
        """Update description text."""
        self.desc_text.delete(1.0, tk.END)
        self.desc_text.insert(1.0, text)

    def initialize_components(self, test_images_dir, backend, cooldown):
        """Initialize AI components."""
        self.update_status("Loading AI models...")

        self.motion_trigger = MotionTrigger(
            cooldown_seconds=cooldown,
            test_images_dir=test_images_dir
        )

        self.vision = SimpleVision()
        self.image_generator = create_generator(backend)

        self.update_status("Ready! Click Start to begin.")

    def generation_loop(self):
        """Main generation loop running in background thread."""
        iteration = 0

        while self.running:
            iteration += 1

            self.update_status(f"Iteration {iteration} - Waiting for motion...")

            # Capture image
            camera_image = self.motion_trigger.simulate_motion_event()

            if camera_image is None:
                time.sleep(1)
                continue

            self.update_status(f"Iteration {iteration} - Captured image!")

            # Analyze with Moondream
            self.update_status(f"Iteration {iteration} - Analyzing with Moondream...")

            if self.previous_output is None:
                description = self.vision.describe_image(camera_image)
            else:
                description = self.vision.describe_two_images(
                    camera_image,
                    self.previous_output
                )

            # Update description in UI
            self.root.after(0, self.update_description, description)

            # Generate image
            self.update_status(f"Iteration {iteration} - Generating image...")

            try:
                output_image = self.image_generator.generate(description)
                self.previous_output = output_image

                # Update image in UI
                self.root.after(0, self.update_image, output_image)
                self.update_status(f"Iteration {iteration} - Complete!")

            except Exception as e:
                print(f"Error generating image: {e}")
                self.update_status(f"Iteration {iteration} - Error: {e}")

            # Wait before next iteration
            time.sleep(2)

    def start_generation(self):
        """Start the generation loop."""
        if not self.running:
            self.running = True
            self.start_btn.config(state=tk.DISABLED)
            self.stop_btn.config(state=tk.NORMAL)

            # Start generation in background thread
            self.thread = threading.Thread(target=self.generation_loop, daemon=True)
            self.thread.start()

    def stop_generation(self):
        """Stop the generation loop."""
        self.running = False
        self.start_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)
        self.update_status("Stopped.")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="AI Picture Frame - UI Version"
    )

    parser.add_argument(
        "--test-images",
        type=str,
        help="Path to directory with test images"
    )

    parser.add_argument(
        "--backend",
        choices=["mock", "api", "diffusers"],
        default="diffusers",
        help="Image generation backend (default: diffusers)"
    )

    parser.add_argument(
        "--cooldown",
        type=int,
        default=30,
        help="Motion detection cooldown in seconds (default: 30)"
    )

    args = parser.parse_args()

    # Create UI
    root = tk.Tk()
    app = PictureFrameUI(root)

    # Initialize components in background
    def init():
        app.initialize_components(
            args.test_images,
            args.backend,
            args.cooldown
        )

    init_thread = threading.Thread(target=init, daemon=True)
    init_thread.start()

    # Run UI
    root.mainloop()


if __name__ == "__main__":
    main()
