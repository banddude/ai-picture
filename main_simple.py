#!/usr/bin/env python3
"""
Simple AI Picture Frame - Pure image compounding

Flow:
1. Capture new image from camera
2. Show Moondream both: new camera image + previous generated image
3. Moondream describes what it sees (no emotion, just raw description)
4. Feed that description to Stable Diffusion
5. Generate new image
6. Repeat
"""

import argparse
import os
import time
from pathlib import Path
from datetime import datetime

from modules.motion import MotionTrigger
from modules.vision_simple import SimpleVision
from modules.image_gen import create_generator


def print_banner():
    """Print application banner."""
    print("=" * 60)
    print("AI Picture Frame - Simple Image Compounding")
    print("=" * 60)
    print()


def main_loop(
    motion_trigger: MotionTrigger,
    vision: SimpleVision,
    image_generator,
    iterations: int = -1,
    interactive: bool = True
):
    """
    Main application loop.

    Args:
        motion_trigger: Motion detection system
        vision: Moondream vision model
        image_generator: Stable Diffusion generator
        iterations: Number of iterations (-1 for infinite)
        interactive: Wait for user input between iterations
    """
    iteration = 0
    previous_output = None

    print("Starting AI Picture Frame...")
    print(f"Iterations: {'infinite' if iterations == -1 else iterations}")
    print(f"Interactive mode: {interactive}")
    print()

    try:
        while iterations == -1 or iteration < iterations:
            iteration += 1

            print(f"\n{'='*60}")
            print(f"Iteration {iteration}")
            print(f"{'='*60}\n")

            # Wait for motion (or user trigger)
            if interactive:
                input("Press Enter to capture next image...")

            # Capture camera image
            camera_image = motion_trigger.simulate_motion_event()

            if camera_image is None:
                print("Cooldown active, skipping...")
                time.sleep(1)
                continue

            print(f"\n[1/3] Camera captured: {camera_image}")

            # Show Moondream both images
            print("\n[2/3] Moondream analyzing images...")

            if previous_output is None:
                print("  First iteration - only camera image")
                description = vision.describe_image(camera_image)
            else:
                print(f"  Comparing camera image + previous output")
                description = vision.describe_two_images(camera_image, previous_output)

            print(f"  Description: {description[:200]}...")

            # Generate new image from description
            print("\n[3/3] Generating image from description...")
            try:
                output_image = image_generator.generate(description)
                print(f"  Generated: {output_image}")
                previous_output = output_image
            except Exception as e:
                print(f"  Error generating image: {e}")
                print("  Continuing anyway...")

            print("\n" + "="*60)
            print(f"Iteration {iteration} complete!")
            print("="*60)

            # Delay between iterations in auto mode
            if not interactive and (iterations == -1 or iteration < iterations):
                time.sleep(2)

    except KeyboardInterrupt:
        print("\n\nInterrupted by user. Shutting down...")
    except Exception as e:
        print(f"\n\nError in main loop: {e}")
        raise


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="AI Picture Frame - Simple image compounding"
    )

    parser.add_argument(
        "--test-images",
        type=str,
        help="Path to directory with test images (enables test mode)"
    )

    parser.add_argument(
        "--backend",
        choices=["mock", "api", "diffusers"],
        default="diffusers",
        help="Image generation backend (default: diffusers)"
    )

    parser.add_argument(
        "--iterations",
        type=int,
        default=-1,
        help="Number of iterations to run (-1 for infinite, default: -1)"
    )

    parser.add_argument(
        "--auto",
        action="store_true",
        help="Non-interactive mode (don't wait for user input)"
    )

    parser.add_argument(
        "--cooldown",
        type=int,
        default=30,
        help="Motion detection cooldown in seconds (default: 30)"
    )

    args = parser.parse_args()

    # Print banner
    print_banner()

    print(f"Configuration:")
    print(f"  Motion Cooldown: {args.cooldown}s")
    print(f"  Test Images: {args.test_images or 'None (will use camera)'}")
    print(f"  Image Backend: {args.backend}")
    print()

    # Initialize components
    print("Initializing components...")

    # Motion detection
    motion_trigger = MotionTrigger(
        cooldown_seconds=args.cooldown,
        test_images_dir=args.test_images
    )

    # Vision (Moondream)
    vision = SimpleVision()
    print("  Using Moondream vision model")

    # Image generation (Stable Diffusion)
    image_generator = create_generator(args.backend)
    print(f"  Using {args.backend} image generator")

    print("\nInitialization complete!")
    print()

    # Run main loop
    main_loop(
        motion_trigger=motion_trigger,
        vision=vision,
        image_generator=image_generator,
        iterations=args.iterations,
        interactive=not args.auto
    )

    print("\nShutdown complete. Goodbye!")


if __name__ == "__main__":
    main()
