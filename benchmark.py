#!/usr/bin/env python3
"""
Benchmark script to measure performance of AI Picture Frame components.
Helps determine minimum hardware requirements.
"""

import time
import psutil
import platform
from datetime import datetime
from modules.vision_simple import SimpleVision
from modules.image_gen import create_generator


def get_system_info():
    """Get system specifications."""
    print("\n" + "="*60)
    print("SYSTEM SPECIFICATIONS")
    print("="*60)
    print(f"Platform: {platform.platform()}")
    print(f"Processor: {platform.processor()}")
    print(f"CPU Cores: {psutil.cpu_count(logical=False)} physical, {psutil.cpu_count(logical=True)} logical")
    print(f"RAM: {psutil.virtual_memory().total / (1024**3):.1f} GB")
    print(f"Python: {platform.python_version()}")
    print("="*60 + "\n")


def benchmark_vision(test_image="test_images/test1.jpg"):
    """Benchmark Moondream vision model."""
    print("\n" + "="*60)
    print("BENCHMARKING MOONDREAM VISION")
    print("="*60)

    vision = SimpleVision()

    # Warm-up run
    print("Warm-up run...")
    vision.describe_image(test_image)

    # Timed runs
    times = []
    for i in range(3):
        print(f"\nRun {i+1}/3...")
        start = time.time()
        cpu_before = psutil.cpu_percent(interval=None)

        description = vision.describe_image(test_image)

        elapsed = time.time() - start
        cpu_after = psutil.cpu_percent(interval=None)

        times.append(elapsed)
        print(f"  Time: {elapsed:.2f}s")
        print(f"  CPU: {cpu_after:.1f}%")
        print(f"  Description: {description[:80]}...")

    avg_time = sum(times) / len(times)
    print(f"\nAverage time: {avg_time:.2f}s")
    print(f"Min time: {min(times):.2f}s")
    print(f"Max time: {max(times):.2f}s")

    return avg_time


def benchmark_image_generation(backend="diffusers"):
    """Benchmark image generation."""
    print("\n" + "="*60)
    print(f"BENCHMARKING IMAGE GENERATION ({backend.upper()})")
    print("="*60)

    generator = create_generator(backend)

    test_prompts = [
        "retro 8bit pixel art image of: a red car on a sunny street",
        "retro 8bit pixel art image of: a person sitting at a desk with a laptop",
        "retro 8bit pixel art image of: a cat sleeping on a couch"
    ]

    times = []
    memory_usage = []

    for i, prompt in enumerate(test_prompts):
        print(f"\nRun {i+1}/{len(test_prompts)}...")
        print(f"Prompt: {prompt[:60]}...")

        mem_before = psutil.virtual_memory().used / (1024**3)
        cpu_before = psutil.cpu_percent(interval=None)
        start = time.time()

        output_path = generator.generate(prompt, f"output/benchmark_{i}.png")

        elapsed = time.time() - start
        mem_after = psutil.virtual_memory().used / (1024**3)
        cpu_after = psutil.cpu_percent(interval=None)

        times.append(elapsed)
        memory_usage.append(mem_after - mem_before)

        print(f"  Time: {elapsed:.2f}s")
        print(f"  CPU: {cpu_after:.1f}%")
        print(f"  Memory delta: {mem_after - mem_before:.2f} GB")
        print(f"  Output: {output_path}")

    avg_time = sum(times) / len(times)
    avg_memory = sum(memory_usage) / len(memory_usage)

    print(f"\nAverage time: {avg_time:.2f}s")
    print(f"Min time: {min(times):.2f}s")
    print(f"Max time: {max(times):.2f}s")
    print(f"Average memory usage: {avg_memory:.2f} GB")

    return avg_time, avg_memory


def estimate_full_cycle(vision_time, gen_time):
    """Estimate full iteration cycle time."""
    print("\n" + "="*60)
    print("FULL CYCLE ESTIMATE")
    print("="*60)

    # First iteration: camera capture + vision + generation
    first_iter = 1.0 + vision_time + gen_time

    # Subsequent iterations: camera capture + vision (camera) + generation
    # (using cached previous image description)
    subsequent_iter = 1.0 + vision_time + gen_time

    print(f"First iteration: ~{first_iter:.1f}s")
    print(f"  - Camera capture: ~1.0s")
    print(f"  - Vision analysis: ~{vision_time:.1f}s")
    print(f"  - Image generation: ~{gen_time:.1f}s")

    print(f"\nSubsequent iterations: ~{subsequent_iter:.1f}s")
    print(f"  - Camera capture: ~1.0s")
    print(f"  - Vision analysis: ~{vision_time:.1f}s (camera only)")
    print(f"  - Image generation: ~{gen_time:.1f}s")

    print(f"\nWith 30s cooldown between motion events:")
    print(f"  Total time per cycle: ~{subsequent_iter + 30:.1f}s")

    iterations_per_hour = 3600 / (subsequent_iter + 30)
    print(f"  Estimated iterations per hour: {iterations_per_hour:.1f}")


def main():
    """Run full benchmark suite."""
    import argparse

    parser = argparse.ArgumentParser(description="Benchmark AI Picture Frame performance")
    parser.add_argument(
        "--backend",
        choices=["mock", "diffusers"],
        default="diffusers",
        help="Image generation backend to benchmark"
    )
    parser.add_argument(
        "--skip-vision",
        action="store_true",
        help="Skip vision model benchmark"
    )
    parser.add_argument(
        "--skip-generation",
        action="store_true",
        help="Skip image generation benchmark"
    )

    args = parser.parse_args()

    print("\n" + "="*60)
    print("AI PICTURE FRAME PERFORMANCE BENCHMARK")
    print("="*60)
    print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    get_system_info()

    vision_time = 0
    gen_time = 0

    if not args.skip_vision:
        try:
            vision_time = benchmark_vision()
        except Exception as e:
            print(f"\nVision benchmark failed: {e}")
            print("Make sure Ollama is running with Moondream model installed")

    if not args.skip_generation:
        try:
            gen_time, memory = benchmark_image_generation(args.backend)
        except Exception as e:
            print(f"\nImage generation benchmark failed: {e}")
            print("Make sure required packages are installed")

    if vision_time > 0 and gen_time > 0:
        estimate_full_cycle(vision_time, gen_time)

    print("\n" + "="*60)
    print("BENCHMARK COMPLETE")
    print("="*60)
    print(f"Finished: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")


if __name__ == "__main__":
    main()
