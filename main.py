#!/usr/bin/env python3
"""
AI Picture Frame - Main Application

Autonomous AI art generator that captures images, detects emotions,
and generates bizarre cumulative artwork.
"""

import argparse
import os
import sys
import time
from pathlib import Path
from dotenv import load_dotenv

from modules.context import EmotionalContext
from modules.motion import MotionTrigger
from modules.vision import EmotionDetector, MockEmotionDetector
from modules.prompt_gen_normal import NormalPromptGenerator
from modules.image_gen import create_generator


def print_banner():
    """Print application banner."""
    print("=" * 60)
    print("AI Picture Frame - Trapped AI Art Experiment")
    print("=" * 60)
    print()


def setup_environment():
    """Load environment variables."""
    load_dotenv()

    config = {
        "ollama_host": os.getenv("OLLAMA_HOST", "http://localhost:11434"),
        "vision_model": os.getenv("VISION_MODEL", "moondream"),
        "motion_cooldown": int(os.getenv("MOTION_COOLDOWN_SECONDS", "30")),
        "output_dir": os.getenv("OUTPUT_DIR", "./output"),
        "context_file": os.getenv("CONTEXT_FILE", "./context.json"),
    }

    # Ensure output directory exists
    os.makedirs(config["output_dir"], exist_ok=True)

    return config


def main_loop(
    motion_trigger: MotionTrigger,
    emotion_detector: EmotionDetector,
    prompt_generator: BizarrePromptGenerator,
    image_generator,
    context: EmotionalContext,
    iterations: int = -1,
    interactive: bool = True
):
    """
    Main application loop.

    Args:
        motion_trigger: Motion detection system
        emotion_detector: Vision-based emotion analyzer
        prompt_generator: Bizarre prompt generator
        image_generator: Image generation backend
        context: Emotional context manager
        iterations: Number of iterations to run (-1 for infinite)
        interactive: If True, wait for user input between iterations
    """
    iteration = 0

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

            # Wait for motion (or user trigger in interactive mode)
            if interactive:
                input("Press Enter to trigger motion detection...")

            # Attempt to capture image
            image_path = motion_trigger.simulate_motion_event()

            if image_path is None:
                print("Cooldown active, skipping...")
                time.sleep(1)
                continue

            print(f"\n[1/4] Image captured: {image_path}")

            # Analyze emotion
            print("\n[2/4] Analyzing emotional content...")
            emotion_data = emotion_detector.analyze_image(image_path)

            print(f"  Mood: {emotion_data['mood']}")
            print(f"  Energy: {emotion_data['energy']}")
            print(f"  Atmosphere: {emotion_data['atmosphere']}")
            print(f"  Description: {emotion_data['raw_description'][:100]}...")

            # Add to context
            context.add_emotion(emotion_data)

            # Check if theme should evolve
            if context.data["generation_count"] % 5 == 0:
                new_theme = prompt_generator.evolve_theme(
                    context.data["emotional_trajectory"]
                )
                context.update_theme(new_theme)
                print(f"\n  Theme evolved: {new_theme}")

            # Increase weirdness
            context.increase_weirdness()

            print(f"\n  Context: {context.get_emotional_summary()}")

            # Generate prompt
            print("\n[3/4] Generating bizarre prompt...")
            prompt = prompt_generator.generate_prompt(emotion_data)
            print(f"  Prompt: {prompt[:200]}...")

            # Generate image
            print("\n[4/4] Generating image...")
            try:
                output_image = image_generator.generate(prompt)
                print(f"  Generated: {output_image}")
            except Exception as e:
                print(f"  Error generating image: {e}")
                print("  Continuing anyway...")

            print("\n" + "="*60)
            print(f"Iteration {iteration} complete!")
            print("="*60)

            # Small delay between iterations in non-interactive mode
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
        description="AI Picture Frame - Autonomous bizarre art generator"
    )

    parser.add_argument(
        "--test-images",
        type=str,
        help="Path to directory with test images (enables test mode)"
    )

    parser.add_argument(
        "--mock",
        action="store_true",
        help="Use mock vision and image generation (for testing without models)"
    )

    parser.add_argument(
        "--backend",
        choices=["mock", "api", "diffusers"],
        default="mock",
        help="Image generation backend (default: mock)"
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
        "--reset-context",
        action="store_true",
        help="Reset emotional context before starting"
    )

    args = parser.parse_args()

    # Print banner
    print_banner()

    # Load configuration
    config = setup_environment()

    print(f"Configuration:")
    print(f"  Vision Model: {config['vision_model']}")
    print(f"  Motion Cooldown: {config['motion_cooldown']}s")
    print(f"  Output Directory: {config['output_dir']}")
    print(f"  Context File: {config['context_file']}")
    print(f"  Test Images: {args.test_images or 'None (will use camera)'}")
    print(f"  Mock Mode: {args.mock}")
    print(f"  Image Backend: {args.backend}")
    print()

    # Initialize components
    print("Initializing components...")

    # Context
    context = EmotionalContext(config["context_file"])
    if args.reset_context:
        print("  Resetting emotional context...")
        context.reset()

    # Motion detection
    motion_trigger = MotionTrigger(
        cooldown_seconds=config["motion_cooldown"],
        test_images_dir=args.test_images
    )

    # Vision/emotion detection
    if args.mock:
        emotion_detector = MockEmotionDetector()
        print("  Using MOCK emotion detector")
    else:
        emotion_detector = EmotionDetector(
            model=config["vision_model"],
            ollama_host=config["ollama_host"]
        )
        print(f"  Using Ollama emotion detector: {config['vision_model']}")

    # Prompt generation
    prompt_generator = NormalPromptGenerator(context)

    # Image generation
    image_generator = create_generator(args.backend)
    print(f"  Using {args.backend} image generator")

    print("\nInitialization complete!")
    print()

    # Run main loop
    main_loop(
        motion_trigger=motion_trigger,
        emotion_detector=emotion_detector,
        prompt_generator=prompt_generator,
        image_generator=image_generator,
        context=context,
        iterations=args.iterations,
        interactive=not args.auto
    )

    print("\nShutdown complete. Goodbye!")


if __name__ == "__main__":
    main()
