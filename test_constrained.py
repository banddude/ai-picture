#!/usr/bin/env python3
"""
Test AI Picture Frame with simulated resource constraints.
Simulates Raspberry Pi 4 performance without Docker.
"""

import os
import sys
import time
import psutil
import resource
import argparse
from datetime import datetime


def set_memory_limit(max_memory_gb):
    """
    Set memory limit for the process (soft limit).
    Note: This only works on Unix systems.
    """
    try:
        # Convert GB to bytes
        max_memory_bytes = int(max_memory_gb * 1024 * 1024 * 1024)

        # Set soft and hard limits
        resource.setrlimit(
            resource.RLIMIT_AS,
            (max_memory_bytes, max_memory_bytes)
        )
        print(f"✓ Memory limit set to {max_memory_gb}GB")
        return True
    except Exception as e:
        print(f"⚠ Could not set memory limit: {e}")
        print("  (Will continue without strict memory limit)")
        return False


def set_cpu_affinity(num_cores):
    """
    Limit process to specific number of CPU cores.
    """
    try:
        # Get current process
        p = psutil.Process()

        # Get available CPUs
        available_cpus = list(range(psutil.cpu_count()))

        # Limit to requested number of cores
        cores_to_use = available_cpus[:num_cores]
        p.cpu_affinity(cores_to_use)

        print(f"✓ CPU affinity set to {num_cores} cores: {cores_to_use}")
        return True
    except Exception as e:
        print(f"⚠ Could not set CPU affinity: {e}")
        print("  (Will continue without strict CPU limit)")
        return False


def monitor_resources(interval=5):
    """
    Monitor and display resource usage in background.
    """
    import threading

    def monitor():
        p = psutil.Process()
        while True:
            cpu_percent = p.cpu_percent(interval=1)
            memory_mb = p.memory_info().rss / (1024 * 1024)
            memory_gb = memory_mb / 1024

            print(f"\n[MONITOR] CPU: {cpu_percent:.1f}% | Memory: {memory_gb:.2f}GB ({memory_mb:.0f}MB)")
            time.sleep(interval)

    thread = threading.Thread(target=monitor, daemon=True)
    thread.start()


def print_system_info():
    """Display system info."""
    print("\n" + "="*60)
    print("CONSTRAINED ENVIRONMENT TEST")
    print("="*60)
    print(f"Host CPU cores: {psutil.cpu_count()}")
    print(f"Host RAM: {psutil.virtual_memory().total / (1024**3):.1f}GB")
    print("="*60 + "\n")


def main():
    parser = argparse.ArgumentParser(
        description="Test AI Picture Frame with simulated hardware constraints"
    )

    parser.add_argument(
        "--profile",
        choices=["rpi4", "lowend", "minimal", "pizero"],
        default="rpi4",
        help="Hardware profile to simulate (default: rpi4)"
    )

    parser.add_argument(
        "--backend",
        choices=["mock", "diffusers"],
        default="diffusers",
        help="Image generation backend"
    )

    parser.add_argument(
        "--monitor",
        action="store_true",
        help="Enable resource monitoring"
    )

    args = parser.parse_args()

    # Define profiles
    profiles = {
        "rpi4": {
            "name": "Raspberry Pi 4",
            "cores": 4,
            "memory_gb": 4
        },
        "lowend": {
            "name": "Low-end Device",
            "cores": 2,
            "memory_gb": 4
        },
        "minimal": {
            "name": "Minimal Device",
            "cores": 2,
            "memory_gb": 2
        },
        "pizero": {
            "name": "Pi Zero / Ultra Budget",
            "cores": 2,
            "memory_gb": 0.5
        }
    }

    profile = profiles[args.profile]

    print_system_info()
    print(f"Simulating: {profile['name']}")
    print(f"  - Cores: {profile['cores']}")
    print(f"  - Memory: {profile['memory_gb']}GB")
    print()

    # Apply constraints
    print("Applying constraints...")
    set_cpu_affinity(profile['cores'])
    set_memory_limit(profile['memory_gb'])
    print()

    # Start monitoring if requested
    if args.monitor:
        print("Starting resource monitor...")
        monitor_resources(interval=5)
        print()

    # Import and run the actual application
    print("="*60)
    print(f"Starting AI Picture Frame with --backend {args.backend}")
    print("="*60)
    print()

    # Set up environment for the backend
    sys.argv = ["main_motion.py", "--backend", args.backend]

    # Import and run main_motion directly (keeps constraints in same process)
    import importlib.util
    spec = importlib.util.spec_from_file_location("main_motion", "main_motion.py")
    main_motion = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(main_motion)


if __name__ == "__main__":
    main()
