#!/usr/bin/env python3
"""
AI Picture Frame - Web UI Version

Simple web interface to view generated images in real-time.
Open http://localhost:5000 in your browser.
"""

import argparse
import os
import threading
import time
from pathlib import Path
from datetime import datetime
from flask import Flask, render_template_string, jsonify, send_file

from modules.motion import MotionTrigger
from modules.vision_simple import SimpleVision
from modules.image_gen import create_generator


app = Flask(__name__)

# Global state
state = {
    "running": False,
    "status": "Initializing...",
    "description": "",
    "current_image": None,
    "iteration": 0,
    "previous_output": None
}

# Components
motion_trigger = None
vision = None
image_generator = None


HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>AI Picture Frame</title>
    <style>
        body {
            background: #000;
            color: #fff;
            font-family: Arial, sans-serif;
            margin: 0;
            padding: 20px;
            text-align: center;
        }
        h1 {
            margin-bottom: 10px;
        }
        #status {
            font-size: 18px;
            margin: 20px 0;
            color: #0f0;
        }
        #image-container {
            margin: 20px auto;
            max-width: 800px;
        }
        #image {
            max-width: 100%;
            border: 2px solid #333;
            border-radius: 8px;
        }
        #description {
            background: #222;
            padding: 15px;
            margin: 20px auto;
            max-width: 800px;
            border-radius: 8px;
            text-align: left;
        }
        .controls {
            margin: 20px 0;
        }
        button {
            background: #333;
            color: #fff;
            border: 2px solid #555;
            padding: 10px 30px;
            font-size: 16px;
            margin: 0 10px;
            cursor: pointer;
            border-radius: 5px;
        }
        button:hover {
            background: #555;
        }
        button:disabled {
            opacity: 0.5;
            cursor: not-allowed;
        }
    </style>
</head>
<body>
    <h1>🖼️ AI Picture Frame</h1>
    <div id="status">Loading...</div>

    <div class="controls">
        <button id="start-btn" onclick="start()">Start</button>
        <button id="stop-btn" onclick="stop()" disabled>Stop</button>
    </div>

    <div id="image-container">
        <img id="image" src="" alt="Generated image will appear here" style="display:none;">
    </div>

    <div id="description"></div>

    <script>
        function updateState() {
            fetch('/state')
                .then(r => r.json())
                .then(data => {
                    document.getElementById('status').textContent = data.status;

                    if (data.current_image) {
                        const img = document.getElementById('image');
                        img.src = '/image/' + data.current_image + '?t=' + Date.now();
                        img.style.display = 'block';
                    }

                    if (data.description) {
                        document.getElementById('description').textContent = data.description;
                    }

                    document.getElementById('start-btn').disabled = data.running;
                    document.getElementById('stop-btn').disabled = !data.running;
                });
        }

        function start() {
            fetch('/start').then(() => updateState());
        }

        function stop() {
            fetch('/stop').then(() => updateState());
        }

        // Update every second
        setInterval(updateState, 1000);
        updateState();
    </script>
</body>
</html>
"""


@app.route('/')
def index():
    """Main page."""
    return render_template_string(HTML_TEMPLATE)


@app.route('/state')
def get_state():
    """Get current state as JSON."""
    return jsonify(state)


@app.route('/start')
def start():
    """Start generation loop."""
    if not state["running"]:
        state["running"] = True
        state["status"] = "Starting..."
        thread = threading.Thread(target=generation_loop, daemon=True)
        thread.start()
    return jsonify({"success": True})


@app.route('/stop')
def stop():
    """Stop generation loop."""
    state["running"] = False
    state["status"] = "Stopped"
    return jsonify({"success": True})


@app.route('/image/<path:filename>')
def serve_image(filename):
    """Serve generated image."""
    image_path = Path("output") / filename
    if image_path.exists():
        return send_file(str(image_path))
    return "Image not found", 404


def generation_loop():
    """Main generation loop."""
    while state["running"]:
        state["iteration"] += 1
        iteration = state["iteration"]

        state["status"] = f"Iteration {iteration} - Waiting for motion..."

        # Capture image
        camera_image = motion_trigger.simulate_motion_event()

        if camera_image is None:
            time.sleep(1)
            continue

        state["status"] = f"Iteration {iteration} - Captured image!"

        # Analyze with Moondream
        state["status"] = f"Iteration {iteration} - Analyzing with Moondream..."

        if state["previous_output"] is None:
            description = vision.describe_image(camera_image)
        else:
            description = vision.describe_two_images(
                camera_image,
                state["previous_output"]
            )

        state["description"] = description

        # Generate image
        state["status"] = f"Iteration {iteration} - Generating image (60+ seconds)..."

        try:
            output_image = image_generator.generate(description)
            state["previous_output"] = output_image
            state["current_image"] = Path(output_image).name
            state["status"] = f"Iteration {iteration} - Complete!"

        except Exception as e:
            print(f"Error generating image: {e}")
            state["status"] = f"Iteration {iteration} - Error: {e}"

        # Wait before next iteration
        time.sleep(2)


def initialize_components(test_images_dir, backend, cooldown):
    """Initialize AI components."""
    global motion_trigger, vision, image_generator

    state["status"] = "Loading AI models..."

    motion_trigger = MotionTrigger(
        cooldown_seconds=cooldown,
        test_images_dir=test_images_dir
    )

    vision = SimpleVision()
    image_generator = create_generator(backend)

    state["status"] = "Ready! Click Start to begin."


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="AI Picture Frame - Web UI"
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

    # Initialize in background
    init_thread = threading.Thread(
        target=lambda: initialize_components(
            args.test_images,
            args.backend,
            args.cooldown
        ),
        daemon=True
    )
    init_thread.start()

    print("\n" + "="*60)
    print("AI Picture Frame - Web UI")
    print("="*60)
    print("\nOpen your browser to: http://localhost:5001")
    print("\nPress Ctrl+C to stop the server.\n")

    # Run Flask
    app.run(host='0.0.0.0', port=5001, debug=False)


if __name__ == "__main__":
    main()
