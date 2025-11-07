# Quick Start Guide

## Installation

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Set up environment:**
   ```bash
   cp .env.example .env
   # Edit .env if needed
   ```

## Running the Proof of Concept

### Option 1: Full Mock Mode (No Models Required)
Perfect for testing the logic without downloading any models:

```bash
python main.py --mock --auto --iterations 5
```

This will:
- Use mock emotion detection (cycles through different moods)
- Use mock image generation (colored rectangles)
- Run 5 iterations automatically
- Save output to `./output/`

### Option 2: With Real Vision Model (Ollama Required)
First, install the model:

```bash
ollama pull moondream
```

Then run:

```bash
python main.py --backend mock --iterations 3
```

This will:
- Use real Moondream for emotion detection
- Use mock image generation
- Run 3 iterations with manual trigger (press Enter)

### Option 3: Full Pipeline (When Ready)

With Stable Diffusion API running:

```bash
# In another terminal, start Stable Diffusion WebUI:
# cd stable-diffusion-webui
# ./webui.sh --api

python main.py --backend api --auto --iterations 3
```

Or with Diffusers (slower, no separate server needed):

```bash
# Uncomment diffusers packages in requirements.txt first
python main.py --backend diffusers --auto --iterations 2
```

## Using Test Images

Create a `test_images/` folder with sample images:

```bash
mkdir test_images
# Add some images to test_images/
python main.py --mock --test-images test_images --auto --iterations 5
```

## Command Line Options

```
--test-images PATH    Use images from directory instead of camera
--mock               Use mock vision and generation (fastest)
--backend TYPE       Image generation: mock, api, or diffusers
--iterations N       Number of runs (-1 = infinite)
--auto              Non-interactive (don't wait for Enter)
--reset-context     Clear emotional history
```

## Example Workflows

### Test the emotional trajectory system:
```bash
python main.py --mock --auto --iterations 10
cat context.json  # View the emotional history
```

### Test prompt generation:
```bash
python main.py --mock --iterations 3
# Watch how prompts evolve with each iteration
```

### Test with real vision model:
```bash
ollama pull moondream
python main.py --test-images test_images --backend mock --auto --iterations 5
```

## Viewing Results

- **Generated images**: `./output/generated_*.png`
- **Emotional context**: `./context.json`
- **Console output**: Shows full prompt, emotion detection, and theme evolution

## Troubleshooting

**"Ollama connection error"**
- Make sure Ollama is running: `ollama list`
- Check OLLAMA_HOST in `.env`

**"No test images found"**
- Add .jpg/.png files to your test_images directory
- Or use `--mock` to skip image input

**"Image generation slow"**
- Use `--backend mock` for instant generation
- For real generation, expect 30-60 seconds on CPU

## Next Steps

Once you've tested the proof of concept:

1. Install actual models (see README.md)
2. Test with real camera (implement camera capture in modules/motion.py)
3. Set up Stable Diffusion for real image generation
4. Deploy to Raspberry Pi hardware

See `PROJECT_PLAN.md` for full hardware specifications.
