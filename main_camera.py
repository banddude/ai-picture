#!/usr/bin/env python3
"""
AI Picture Frame - Camera Button Version

Click button to:
1. Capture from webcam
2. Compare with last generated image (if exists)
3. Generate new image from combined descriptions
"""

import os
import threading
from pathlib import Path
from datetime import datetime
from flask import Flask, render_template_string, jsonify, send_file
import cv2

from modules.vision_simple import SimpleVision
from modules.image_gen import create_generator


app = Flask(__name__)

# Global state
state = {
    "status": "Ready! Click 'Capture & Generate' to start.",
    "description": "",
    "current_image": None,
    "iteration": 0,
    "previous_output": None,
    "generating": False
}

# Components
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
            min-height: 30px;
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
            min-height: 60px;
        }
        .controls {
            margin: 20px 0;
        }
        button {
            background: #333;
            color: #fff;
            border: 2px solid #555;
            padding: 15px 40px;
            font-size: 18px;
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
        .info {
            color: #888;
            font-size: 14px;
            margin-top: 10px;
        }
    </style>
</head>
<body>
    <h1>📷 AI Picture Frame</h1>
    <div id="status">Loading...</div>

    <div class="controls">
        <button id="capture-btn" onclick="captureAndGenerate()">Capture & Generate</button>
    </div>
    <div class="info">Click to capture from webcam and generate AI art</div>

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

                    document.getElementById('capture-btn').disabled = data.generating;
                });
        }

        function captureAndGenerate() {
            document.getElementById('capture-btn').disabled = true;
            document.getElementById('status').textContent = 'Capturing...';

            fetch('/capture')
                .then(r => r.json())
                .then(data => {
                    if (data.success) {
                        updateState();
                    } else {
                        alert('Error: ' + data.error);
                    }
                });
        }

        // Update every 2 seconds
        setInterval(updateState, 2000);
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


@app.route('/capture')
def capture():
    """Capture from camera and generate image."""
    if state["generating"]:
        return jsonify({"success": False, "error": "Already generating"})

    # Start generation in background
    thread = threading.Thread(target=capture_and_generate, daemon=True)
    thread.start()

    return jsonify({"success": True})


@app.route('/image/<path:filename>')
def serve_image(filename):
    """Serve generated image."""
    image_path = Path("output") / filename
    if image_path.exists():
        return send_file(str(image_path))
    return "Image not found", 404


def capture_from_webcam():
    """Capture a single frame from webcam."""
    # Create captures directory
    os.makedirs("captures", exist_ok=True)

    # Open webcam
    cap = cv2.VideoCapture(0)

    if not cap.isOpened():
        raise Exception("Could not open webcam")

    # Give camera time to warm up
    for _ in range(5):
        cap.read()

    # Capture frame
    ret, frame = cap.read()
    cap.release()

    if not ret:
        raise Exception("Failed to capture image")

    # Save image
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    image_path = f"captures/capture_{timestamp}.jpg"
    cv2.imwrite(image_path, frame)

    return image_path


def capture_and_generate():
    """Main generation function."""
    try:
        state["generating"] = True
        state["iteration"] += 1
        iteration = state["iteration"]

        # Step 1: Capture from camera
        status_msg = f"Iteration {iteration} - Capturing from webcam..."
        state["status"] = status_msg
        print(status_msg, flush=True)

        camera_image = capture_from_webcam()
        print(f"✓ Captured image: {camera_image}", flush=True)

        status_msg = f"Iteration {iteration} - Analyzing with Moondream..."
        state["status"] = status_msg
        print(status_msg, flush=True)

        # Step 2: Describe camera image
        print("  Describing camera image...", flush=True)
        camera_desc = vision.describe_image(camera_image)
        print(f"✓ Camera description: {camera_desc}", flush=True)

        # Step 3: Build prompt
        if state["previous_output"] is None:
            # First iteration: just use camera description
            combined_desc = camera_desc
        else:
            # Get description of previously generated image
            print("  Describing previous generated image...", flush=True)
            previous_desc = vision.describe_image(state["previous_output"])
            print(f"✓ Generated image description: {previous_desc}", flush=True)

            # Concatenate: generated image description + camera description
            combined_desc = f"{previous_desc} {camera_desc}"

        state["description"] = combined_desc
        print(f"\n→ Combined prompt: {combined_desc}\n", flush=True)

        # Step 4: Generate new image
        status_msg = f"Iteration {iteration} - Generating image (60+ seconds)..."
        state["status"] = status_msg
        print(status_msg, flush=True)

        output_image = image_generator.generate(combined_desc)
        print(f"✓ Generated image: {output_image}", flush=True)

        state["previous_output"] = output_image
        state["current_image"] = Path(output_image).name

        status_msg = f"Iteration {iteration} - Complete! Click again to continue."
        state["status"] = status_msg
        print(f"\n{status_msg}\n", flush=True)

    except Exception as e:
        error_msg = f"Error: {e}"
        print(error_msg, flush=True)
        state["status"] = error_msg

    finally:
        state["generating"] = False


def initialize_components(backend):
    """Initialize AI components."""
    global vision, image_generator

    state["status"] = "Loading AI models..."

    vision = SimpleVision()
    image_generator = create_generator(backend)

    state["status"] = "Ready! Click 'Capture & Generate' to start."


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(
        description="AI Picture Frame - Camera Button Version"
    )

    parser.add_argument(
        "--backend",
        choices=["mock", "api", "diffusers"],
        default="diffusers",
        help="Image generation backend (default: diffusers)"
    )

    args = parser.parse_args()

    # Initialize in background
    init_thread = threading.Thread(
        target=lambda: initialize_components(args.backend),
        daemon=True
    )
    init_thread.start()

    print("\n" + "="*60)
    print("AI Picture Frame - Camera Button Version")
    print("="*60)
    print("\nOpen your browser to: http://localhost:5001")
    print("\nPress Ctrl+C to stop the server.\n")

    # Run Flask
    app.run(host='0.0.0.0', port=5001, debug=False)


if __name__ == "__main__":
    main()
