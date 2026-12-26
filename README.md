# AI Picture Frame

**[Reservoir for Samsung The Frame](FRAME.md)** creates evolving 4K landscapes with optional UniFi Protect input. It runs locally, respects the TV's current mode, and keeps camera frames in memory. Start with the [installation and controls](FRAME.md#operating-the-installation).

## Original webcam experiment

An interactive AI art installation that uses motion detection to capture camera images and generate abstract illustrations based on visual analysis. The system combines computer vision with generative AI to create a continuously evolving digital art piece.

## Overview

The AI Picture Frame detects motion, captures an image from the camera, analyzes it using a vision model, and generates an artistic illustration based on the description. Each generated image is then fed back into the system, creating an evolving feedback loop of AI-generated art.

## Features

- **Motion Detection**: Uses OpenCV to detect movement and trigger captures
- **Vision Analysis**: Moondream vision model describes captured images in concise terms
- **Image Generation**: Stable Diffusion (tiny-sd model) creates illustrations based on descriptions
- **Web Interface**: Real-time browser-based display with live logging
- **Feedback Loop**: Each generated image influences the next iteration
- **Resource Efficient**: Optimized for low-power devices like Raspberry Pi

## Quick Start

### Prerequisites

- Python 3.8+
- Ollama installed and running locally
- Webcam or camera

### Installation

```bash
# Clone the repository
git clone <repository-url>
cd ai-picture

# Install dependencies
pip install -r requirements.txt

# Pull required Ollama model
ollama pull moondream

# Create output directory
mkdir -p output
```

### Running the Application

```bash
# Start the motion detection server
python main_motion.py --backend diffusers

# Open your browser to http://localhost:5001
```

The application will:
1. Wait for motion detection
2. Capture an image from your camera
3. Analyze it with Moondream
4. Generate an artistic illustration
5. Display both images in the browser
6. Use the generated image in the next iteration

## Usage

### Main Application (Motion Detection)

```bash
python main_motion.py --backend diffusers
```

This starts a Flask web server on port 5001 with motion detection enabled.

### Testing Modes

#### With Test Images
```bash
python main.py --backend diffusers --test-images test_images --auto --iterations 3
```

#### With Webcam
```bash
python main_camera.py --backend diffusers
```

### Backend Options

- `--backend diffusers`: Use local Stable Diffusion (recommended, ~2GB RAM)
- `--backend mock`: Use mock generator for testing (no image generation)
- `--backend api`: Use Stable Diffusion WebUI API (requires separate server)

## Project Structure

```
ai-picture/
├── main_motion.py           # Main application with motion detection
├── main.py                  # Test harness with test images
├── main_camera.py           # Direct camera capture mode
├── main_web.py              # Web interface only
├── main_simple.py           # Simplified test mode
├── modules/
│   ├── vision_simple.py     # Moondream vision analysis
│   ├── image_gen.py         # Image generation backends
│   └── motion_detector.py   # Motion detection logic
├── templates/
│   └── index.html           # Web interface template
├── output/                  # Generated images and captures
├── test_images/             # Sample images for testing
└── requirements.txt         # Python dependencies
```

## Configuration

### Image Generation Settings

Edit `modules/image_gen.py` to adjust:
- Image resolution (default: 200x200)
- Inference steps (default: 25)
- Model selection

### Vision Analysis

Edit `modules/vision_simple.py` to modify:
- Description prompt format
- Ollama host URL
- Model selection

### Motion Detection

Edit `main_motion.py` to configure:
- Motion sensitivity thresholds
- Capture cooldown period
- Display scaling

## Requirements

### Hardware

- **Minimum**: Any machine with Python 3.8+, 2GB RAM, webcam
- **Recommended**: 4GB+ RAM for smooth operation
- **Raspberry Pi 4**: Tested and working with 4GB model

### Software

- Python 3.8 or higher
- Ollama (for Moondream vision model)
- OpenCV (for camera and motion detection)
- PyTorch and Diffusers (for local image generation)

See `requirements.txt` for complete dependencies.

## How It Works

### 1. Motion Detection
- Continuously monitors camera feed for movement
- Uses frame difference algorithm to detect changes
- Triggers capture after motion settles

### 2. Vision Analysis
- Captures high-resolution image from camera
- Sends to Moondream via Ollama for description
- Receives brief, concise description (5 words or less)

### 3. Image Generation
- Combines camera description with previous output description
- Creates prompt: "a single item illustration on a plain color background based on: {description}"
- Generates 200x200 image using Stable Diffusion tiny-sd model
- Takes 40-60 seconds on CPU

### 4. Display
- Shows both camera capture and generated image in browser
- Scales images for display (600px)
- Logs all steps in real-time
- Uses generated image as context for next iteration

## Performance

### Generation Times (CPU)
- Vision analysis: ~2-5 seconds
- Image generation: ~40-60 seconds
- Total cycle: ~60-90 seconds

### Memory Usage
- Base application: ~500MB
- With model loaded: ~1.5-2GB
- Peak during generation: ~2-2.5GB

## Testing

### Resource Monitoring
```bash
python test_monitor_only.py --target-memory-gb 2.0 --backend diffusers
```

### Simulated Constraints
```bash
python test_constrained.py --profile rpi4 --backend diffusers --monitor
```

Available profiles:
- `rpi4`: Raspberry Pi 4 (4 cores, 4GB RAM)
- `minimal`: Minimal device (2 cores, 2GB RAM)
- `lowend`: Low-end device (2 cores, 4GB RAM)
- `pizero`: Ultra budget (2 cores, 512MB RAM)

## Troubleshooting

### Camera Not Found
- Check camera permissions
- Verify camera index in code (default: 0)
- Try listing cameras: `ls /dev/video*`

### Ollama Connection Error
- Ensure Ollama is running: `ollama serve`
- Check Ollama status: `ollama list`
- Verify moondream is installed: `ollama pull moondream`

### Out of Memory
- Reduce image resolution in `modules/image_gen.py`
- Reduce inference steps (trade quality for speed)
- Use `--backend mock` for testing without generation

### Slow Generation
- This is normal on CPU (40-60 seconds expected)
- Consider using GPU if available
- Reduce inference steps for faster generation

## Development

### Adding New Vision Prompts
Edit `modules/vision_simple.py`:
```python
"prompt": "Your custom prompt here"
```

### Changing Art Style
Edit `main_motion.py` line 539:
```python
artistic_prompt = f"your style prompt: {combined_desc}"
```

### Custom Image Backends
Implement new backend in `modules/image_gen.py` by subclassing `ImageGenerator`.

## Future Enhancements

- [ ] E-ink display support
- [ ] Solar power integration
- [ ] Multiple art style profiles
- [ ] Historical image gallery
- [ ] Motion tracking statistics
- [ ] Remote monitoring/control

## License

MIT License

## Acknowledgments

- Moondream vision model by vikhyatk
- Stable Diffusion by Stability AI
- segmind/tiny-sd model for efficient generation
