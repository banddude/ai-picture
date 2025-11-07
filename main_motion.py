#!/usr/bin/env python3
"""
AI Picture Frame - Motion Detection Version

Automatically detects motion in webcam and generates art.
30 second cooldown between captures.
"""

import os
import threading
import time
import random
from pathlib import Path
from datetime import datetime, timedelta
from flask import Flask, render_template_string, jsonify, send_file
import cv2
import numpy as np

from modules.vision_simple import SimpleVision
from modules.image_gen import create_generator


app = Flask(__name__)

# Global state
state = {
    "status": "Initializing...",
    "description": "",
    "current_image": None,
    "current_camera_image": None,
    "iteration": 0,
    "previous_output": None,
    "generating": False,
    "motion_active": False,
    "last_capture_time": None,
    "cooldown_remaining": 0,
    "log": []  # Console log entries
}

# Components
vision = None
image_generator = None
motion_thread = None


HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>AI Picture Frame - Motion</title>
    <style>
        body {
            background: #000;
            color: #0f0;
            font-family: 'Courier New', monospace;
            margin: 0;
            padding: 20px;
        }
        h1 {
            margin-bottom: 10px;
            text-align: center;
            color: #0f0;
        }
        #status {
            font-size: 16px;
            margin: 10px 0;
            color: #0f0;
            text-align: center;
        }
        #image-container {
            margin: 20px auto;
            max-width: 600px;
            text-align: center;
        }
        #image {
            max-width: 100%;
            border: 2px solid #0f0;
        }
        .controls {
            margin: 20px 0;
            text-align: center;
        }
        button {
            background: #000;
            color: #0f0;
            border: 2px solid #0f0;
            padding: 10px 30px;
            font-size: 16px;
            font-family: 'Courier New', monospace;
            cursor: pointer;
        }
        button:hover {
            background: #0f0;
            color: #000;
        }
        button:disabled {
            opacity: 0.5;
            cursor: not-allowed;
        }
        .active {
            background: #0f0 !important;
            color: #000 !important;
        }
        #console {
            background: #000;
            border: 2px solid #0f0;
            margin: 20px auto;
            padding: 15px;
            max-width: 1200px;
            height: 400px;
            overflow-y: auto;
            font-size: 12px;
            line-height: 1.6;
        }
        .log-entry {
            margin: 10px 0;
            padding: 10px 0;
            border-top: 1px solid #0a0;
        }
        .log-time {
            color: #0f0;
            font-weight: bold;
        }
        .log-label {
            color: #0a0;
        }
        .log-value {
            color: #0f0;
            margin-left: 10px;
        }
        #live-log {
            background: #000;
            border: 2px solid #0f0;
            margin: 20px auto;
            padding: 15px;
            max-width: 1200px;
            height: 500px;
            overflow-y: auto;
            font-size: 13px;
            line-height: 1.8;
        }
        .live-log-entry {
            margin: 3px 0;
            display: flex;
            gap: 10px;
        }
        .live-log-time {
            color: #0a0;
            font-weight: bold;
            min-width: 100px;
        }
        .live-log-msg {
            color: #0f0;
        }
        .live-log-type-alert {
            color: #ff0;
            font-weight: bold;
        }
        .live-log-type-success {
            color: #0f0;
        }
        .live-log-type-error {
            color: #f00;
            font-weight: bold;
        }
        .live-log-type-header {
            color: #0ff;
            font-weight: bold;
        }
        .live-log-type-prompt {
            color: #f0f;
            font-style: italic;
        }
    </style>
</head>
<body>
    <h1>AI PICTURE FRAME - MOTION DETECTION</h1>
    <div id="status">LOADING...</div>

    <div class="controls">
        <button id="motion-btn" onclick="toggleMotion()">START MOTION DETECTION</button>
    </div>

    <div id="image-container">
        <div style="display: flex; gap: 20px; justify-content: center; flex-wrap: wrap;">
            <div style="flex: 1; min-width: 300px; max-width: 600px;">
                <h3 style="color: #0f0; text-align: center;">CAMERA CAPTURE</h3>
                <img id="camera-image" src="" alt="Camera capture will appear here" style="max-width: 100%; border: 2px solid #0f0; display: none;">
            </div>
            <div style="flex: 1; min-width: 300px; max-width: 600px;">
                <h3 style="color: #0f0; text-align: center;">GENERATED IMAGE</h3>
                <img id="generated-image" src="" alt="Generated image will appear here" style="width: 600px; height: 600px; border: 2px solid #0f0; display: none; image-rendering: pixelated; image-rendering: -moz-crisp-edges; image-rendering: crisp-edges;">
            </div>
        </div>
    </div>

    <h2 style="color: #0f0; margin-top: 30px;">LIVE LOG</h2>
    <div id="live-log"></div>

    <h2 style="color: #0f0; margin-top: 30px;">SUMMARY LOG</h2>
    <div id="console"></div>

    <script>
        function updateState() {
            fetch('/state')
                .then(r => r.json())
                .then(data => {
                    document.getElementById('status').textContent = data.status.toUpperCase();

                    if (data.current_camera_image) {
                        const img = document.getElementById('camera-image');
                        img.src = '/image/' + data.current_camera_image + '?t=' + Date.now();
                        img.style.display = 'block';
                    }

                    if (data.current_image) {
                        const img = document.getElementById('generated-image');
                        img.src = '/image/' + data.current_image + '?t=' + Date.now();
                        img.style.display = 'block';
                    }

                    // Update live log
                    const liveLogDiv = document.getElementById('live-log');
                    if (data.live_log && data.live_log.length > 0) {
                        liveLogDiv.innerHTML = '';
                        data.live_log.forEach(entry => {
                            const div = document.createElement('div');
                            div.className = `live-log-entry live-log-type-${entry.type}`;
                            div.innerHTML = `
                                <span class="live-log-time">[${entry.time}]</span>
                                <span class="live-log-msg">${entry.message}</span>
                            `;
                            liveLogDiv.appendChild(div);
                        });
                        // Auto-scroll to bottom
                        liveLogDiv.scrollTop = liveLogDiv.scrollHeight;
                    }

                    // Update console log
                    const consoleDiv = document.getElementById('console');
                    consoleDiv.innerHTML = '';
                    data.log.slice().reverse().forEach(entry => {
                        const div = document.createElement('div');
                        div.className = 'log-entry';
                        div.innerHTML = `
                            <div><span class="log-time">[${entry.time}]</span> <span class="log-label">ITERATION:</span> <span class="log-value">${entry.iteration}</span></div>
                            <div><span class="log-label">CAMERA:</span> <span class="log-value">${entry.camera_path}</span></div>
                            <div><span class="log-label">DESCRIPTION:</span> <span class="log-value">${entry.description}</span></div>
                            <div><span class="log-label">PROMPT:</span> <span class="log-value">${entry.prompt}</span></div>
                            <div><span class="log-label">OUTPUT:</span> <span class="log-value">${entry.output_path}</span> <span class="log-time">[${entry.gen_time}]</span></div>
                        `;
                        consoleDiv.appendChild(div);
                    });

                    // Update button
                    const btn = document.getElementById('motion-btn');
                    if (data.motion_active) {
                        btn.textContent = 'STOP MOTION DETECTION';
                        btn.classList.add('active');
                    } else {
                        btn.textContent = 'START MOTION DETECTION';
                        btn.classList.remove('active');
                    }
                });
        }

        function toggleMotion() {
            const endpoint = state.motion_active ? '/stop_motion' : '/start_motion';
            fetch(endpoint).then(() => updateState());
        }

        // Update every second
        setInterval(updateState, 1000);
        updateState();

        // Store state globally for button
        let state = {};
        setInterval(() => {
            fetch('/state').then(r => r.json()).then(data => { state = data; });
        }, 1000);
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
    # Update cooldown remaining
    if state["last_capture_time"]:
        elapsed = (datetime.now() - state["last_capture_time"]).total_seconds()
        remaining = max(0, int(30 - elapsed))
        state["cooldown_remaining"] = remaining
    else:
        state["cooldown_remaining"] = 0

    return jsonify(state)


@app.route('/start_motion')
def start_motion():
    """Start motion detection."""
    global motion_thread

    if not state["motion_active"]:
        state["motion_active"] = True
        state["status"] = "Motion detection active - waiting for movement..."
        motion_thread = threading.Thread(target=motion_detection_loop, daemon=True)
        motion_thread.start()

    return jsonify({"success": True})


@app.route('/stop_motion')
def stop_motion():
    """Stop motion detection."""
    state["motion_active"] = False
    state["status"] = "Motion detection stopped"
    return jsonify({"success": True})


@app.route('/image/<path:filename>')
def serve_image(filename):
    """Serve generated or captured image."""
    # Try output directory first
    image_path = Path("output") / filename
    if image_path.exists():
        return send_file(str(image_path))

    # Try captures directory
    image_path = Path("captures") / filename
    if image_path.exists():
        return send_file(str(image_path))

    return "Image not found", 404


def is_cooldown_active():
    """Check if cooldown is active."""
    if state["last_capture_time"] is None:
        return False

    elapsed = (datetime.now() - state["last_capture_time"]).total_seconds()
    return elapsed < 30


def capture_from_webcam():
    """Capture a single frame from webcam."""
    os.makedirs("captures", exist_ok=True)

    cap = cv2.VideoCapture(1)  # Use Mac built-in camera (0 is Continuity Camera)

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


def motion_detection_loop():
    """Main motion detection loop."""
    print("Starting motion detection...")

    # Open webcam (use Mac built-in camera)
    cap = cv2.VideoCapture(1)

    if not cap.isOpened():
        state["status"] = "Error: Could not open webcam"
        state["motion_active"] = False
        return

    # Read first frame
    ret, frame1 = cap.read()
    if not ret:
        state["status"] = "Error: Could not read from webcam"
        state["motion_active"] = False
        cap.release()
        return

    # Convert to grayscale and blur
    gray1 = cv2.cvtColor(frame1, cv2.COLOR_BGR2GRAY)
    gray1 = cv2.GaussianBlur(gray1, (21, 21), 0)

    print("Motion detection running...")

    while state["motion_active"]:
        # Read current frame
        ret, frame2 = cap.read()
        if not ret:
            time.sleep(0.1)
            continue

        # Convert to grayscale and blur
        gray2 = cv2.cvtColor(frame2, cv2.COLOR_BGR2GRAY)
        gray2 = cv2.GaussianBlur(gray2, (21, 21), 0)

        # Compute difference
        frame_delta = cv2.absdiff(gray1, gray2)
        thresh = cv2.threshold(frame_delta, 25, 255, cv2.THRESH_BINARY)[1]
        thresh = cv2.dilate(thresh, None, iterations=2)

        # Find contours
        contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        # Check for significant motion
        motion_detected = False
        for contour in contours:
            if cv2.contourArea(contour) > 5000:  # Minimum area threshold
                motion_detected = True
                break

        if motion_detected and not is_cooldown_active() and not state["generating"]:
            print("Motion detected! Triggering capture...")
            state["status"] = "Motion detected! Capturing..."
            add_live_log("🔴 MOTION DETECTED!", "alert")

            # Set generating flag BEFORE starting thread to avoid race condition
            state["generating"] = True

            # Trigger capture and generation
            cap.release()
            thread = threading.Thread(target=capture_and_generate, daemon=True)
            thread.start()

            # Wait for generation to complete before resuming motion detection
            while state["generating"]:
                time.sleep(1)

            # Reopen camera
            cap = cv2.VideoCapture(1)
            ret, frame1 = cap.read()
            if ret:
                gray1 = cv2.cvtColor(frame1, cv2.COLOR_BGR2GRAY)
                gray1 = cv2.GaussianBlur(gray1, (21, 21), 0)

            continue

        # Update reference frame
        gray1 = gray2

        # Small delay
        time.sleep(0.1)

    cap.release()
    print("Motion detection stopped")


def add_live_log(message, log_type="info"):
    """Add a live log entry with timestamp."""
    timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
    log_entry = {
        "time": timestamp,
        "type": log_type,
        "message": message
    }
    if "live_log" not in state:
        state["live_log"] = []
    state["live_log"].append(log_entry)
    # Keep only last 50 entries
    if len(state["live_log"]) > 50:
        state["live_log"] = state["live_log"][-50:]


def capture_and_generate():
    """Capture and generate image."""
    try:
        # Note: generating flag already set by motion detection loop
        capture_time = datetime.now()
        state["last_capture_time"] = capture_time
        state["iteration"] += 1
        iteration = state["iteration"]

        add_live_log(f"=== ITERATION {iteration} STARTED ===", "header")

        # Capture from camera
        state["status"] = f"Iteration {iteration} - Capturing from webcam..."
        add_live_log("Capturing from webcam...")
        camera_image = capture_from_webcam()
        state["current_camera_image"] = Path(camera_image).name
        add_live_log(f"✓ Camera capture: {camera_image}", "success")

        # Update status to show camera image is ready
        state["status"] = f"Iteration {iteration} - Camera captured! Analyzing..."

        # Brief pause to let browser update before we start heavy processing
        import time
        time.sleep(0.5)

        add_live_log("Analyzing with Moondream...")

        # Get descriptions
        if state["previous_output"] is None:
            # First iteration
            add_live_log("Describing camera image...")
            camera_desc = vision.describe_image(camera_image)
            add_live_log(f"✓ Camera description: {camera_desc}", "success")
            combined_desc = camera_desc
        else:
            # Subsequent iterations: describe camera and use cached description
            add_live_log("Describing camera image...")
            camera_desc = vision.describe_image(camera_image)
            add_live_log(f"✓ Camera description: {camera_desc}", "success")

            # Use cached description from previous iteration
            if "previous_output_desc" in state and state["previous_output_desc"]:
                previous_desc = state["previous_output_desc"]
                add_live_log(f"✓ Using cached generated image description: {previous_desc}", "success")
            else:
                # Fallback if cache doesn't exist
                add_live_log("Describing previous generated image...")
                previous_desc = vision.describe_image(state["previous_output"])
                add_live_log(f"✓ Generated image description: {previous_desc}", "success")

            combined_desc = f"{camera_desc} {previous_desc}"

        # Prompt format requested by user
        artistic_prompt = f"a single item illustration on a plain color background based on the following: {combined_desc}"

        state["description"] = artistic_prompt
        add_live_log(f"→ Prompt: {artistic_prompt}", "prompt")

        # Generate image
        state["status"] = f"Iteration {iteration} - Generating image..."
        add_live_log("Generating image (200x200, 25 steps, ~40-60s on CPU)...")

        output_image = image_generator.generate(artistic_prompt)
        gen_time = datetime.now()
        add_live_log(f"✓ Generated image: {output_image}", "success")

        # Update display immediately so user sees the generated image
        state["previous_output"] = output_image
        state["current_image"] = Path(output_image).name
        state["status"] = f"Iteration {iteration} - Image generated! Analyzing..."

        # Brief pause to let browser display the image
        import time
        time.sleep(0.5)

        # Pre-describe the generated image for next iteration
        add_live_log("Pre-analyzing generated image for next iteration...")
        generated_desc = vision.describe_image(output_image)
        add_live_log(f"✓ Generated image description (cached): {generated_desc}", "success")

        state["previous_output_desc"] = generated_desc  # Cache the description
        state["status"] = "Motion detection active - waiting for movement..."

        add_live_log(f"=== ITERATION {iteration} COMPLETE ===", "header")

        # Add summary log entry
        log_entry = {
            "time": capture_time.strftime("%H:%M:%S"),
            "iteration": iteration,
            "camera_path": camera_image,
            "description": combined_desc,
            "prompt": combined_desc,
            "output_path": output_image,
            "gen_time": gen_time.strftime("%H:%M:%S")
        }
        state["log"].append(log_entry)

        # Keep only last 20 entries
        if len(state["log"]) > 20:
            state["log"] = state["log"][-20:]

    except Exception as e:
        error_msg = f"Error: {e}"
        print(error_msg)
        add_live_log(error_msg, "error")
        state["status"] = error_msg

    finally:
        state["generating"] = False


def initialize_components(backend):
    """Initialize AI components."""
    global vision, image_generator, motion_thread

    state["status"] = "Loading AI models..."

    vision = SimpleVision()
    image_generator = create_generator(backend)

    state["status"] = "Starting motion detection..."

    # Auto-start motion detection
    state["motion_active"] = True
    motion_thread = threading.Thread(target=motion_detection_loop, daemon=True)
    motion_thread.start()

    state["status"] = "Motion detection active - waiting for movement..."


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(
        description="AI Picture Frame - Motion Detection"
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
    print("AI Picture Frame - Motion Detection")
    print("="*60)
    print("\nOpen your browser to: http://localhost:5001")
    print("\nPress Ctrl+C to stop the server.\n")

    # Run Flask
    app.run(host='0.0.0.0', port=5001, debug=False)


if __name__ == "__main__":
    main()
