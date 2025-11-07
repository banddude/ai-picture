#!/usr/bin/env python3
"""
Test AI Picture Frame with resource monitoring only.
macOS doesn't support CPU affinity or memory limits well,
so this just monitors actual usage.
"""

import os
import sys
import time
import psutil
import argparse
import threading
from datetime import datetime


def monitor_resources(interval=5, target_memory_gb=None):
    """
    Monitor and display resource usage in background.
    Warns if memory exceeds target.
    """
    def monitor():
        p = psutil.Process()
        max_memory_seen = 0

        while True:
            try:
                cpu_percent = p.cpu_percent(interval=1)
                memory_mb = p.memory_info().rss / (1024 * 1024)
                memory_gb = memory_mb / 1024

                if memory_gb > max_memory_seen:
                    max_memory_seen = memory_gb

                status = f"[MONITOR] CPU: {cpu_percent:.1f}% | Memory: {memory_gb:.2f}GB ({memory_mb:.0f}MB) | Peak: {max_memory_seen:.2f}GB"

                if target_memory_gb and memory_gb > target_memory_gb:
                    status += f" ⚠️ EXCEEDS TARGET {target_memory_gb}GB!"

                print(status)
                time.sleep(interval)
            except:
                break

    thread = threading.Thread(target=monitor, daemon=True)
    thread.start()


def main():
    parser = argparse.ArgumentParser(
        description="Test AI Picture Frame with resource monitoring (macOS compatible)"
    )

    parser.add_argument(
        "--target-memory-gb",
        type=float,
        default=2.0,
        help="Target memory limit in GB (for monitoring, not enforced)"
    )

    parser.add_argument(
        "--backend",
        choices=["mock", "diffusers"],
        default="diffusers",
        help="Image generation backend"
    )

    args = parser.parse_args()

    print("\n" + "="*60)
    print("AI PICTURE FRAME - RESOURCE MONITORING")
    print("="*60)
    print(f"Host CPU cores: {psutil.cpu_count()}")
    print(f"Host RAM: {psutil.virtual_memory().total / (1024**3):.1f}GB")
    print(f"Target memory: {args.target_memory_gb}GB (monitoring only)")
    print("="*60 + "\n")

    print("Starting resource monitor...")
    monitor_resources(interval=5, target_memory_gb=args.target_memory_gb)
    print()

    # Set up environment for the backend
    sys.argv = ["main_motion.py", "--backend", args.backend]

    # Import and run main_motion directly
    print("="*60)
    print(f"Starting AI Picture Frame with --backend {args.backend}")
    print("="*60)
    print()

    import importlib.util
    spec = importlib.util.spec_from_file_location("main_motion", "main_motion.py")
    main_motion = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(main_motion)


if __name__ == "__main__":
    main()
