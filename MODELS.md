# Model Information

## Vision Models (Emotion Detection)

### Recommended: Moondream 0.5B
- **Size**: 375-479 MB (compressed)
- **Parameters**: 512 million
- **Runtime Memory**: ~1GB
- **Processing Time**: 8-10 seconds per image on Pi
- **Availability**: Hugging Face (not yet on Ollama official)
- **Installation**: Manual setup required
- **Best for**: Raspberry Pi Zero/Low-power devices

### Fallback: Moondream2
- **Size**: 2.84 GB
- **Parameters**: 1.86 billion
- **Runtime Memory**: 9-10 GB
- **Processing Time**: 22-25 seconds per image
- **Availability**: Ollama official
- **Installation**: `ollama pull moondream`
- **Best for**: Development on desktop/laptop

### Other Options
- **LLaVA 7B**: Good quality, 5.5GB, requires 8GB+ RAM
- **MiniCPM-V 2.6**: 8.1B params, ~5.5GB, excellent OCR
- **SmolVLM2**: Lightweight, optimized for VQA

## Image Generation Models

### Important Note
**Ollama does NOT support image generation natively.** You must use a separate tool.

### Recommended: Segmind Vega (via Diffusers)
- **Size**: 3.29 GB
- **Parameters**: 745 million
- **Speed**: 0.86 sec on GPU, ~45 sec on Pi 5
- **Quality**: Good balance of size and output
- **Installation**:
  ```python
  from diffusers import StableDiffusionPipeline
  pipe = StableDiffusionPipeline.from_pretrained("segmind/tiny-sd")
  ```

### Alternative: KOALA-700M
- **Size**: ~2.5 GB
- **Parameters**: 700 million
- **Speed**: Similar to Segmind Vega
- **Installation**: `etri-vilab/koala-700m` on Hugging Face

### For Raspberry Pi: OnnxStream
- **Size**: Optimized for ARM
- **Memory**: Can run in 298MB RAM
- **Speed**: 15-30+ minutes per image on Pi Zero 2 W
- **Speed**: 3+ minutes per image on Pi 5
- **Quality**: Lower, but functional
- **Best for**: Pure autonomy, no GPU

### Via API: Automatic1111 Stable Diffusion
- **Setup**: Run stable-diffusion-webui with `--api` flag
- **Models**: Any Stable Diffusion checkpoint
- **Pros**: Full control, best quality
- **Cons**: Requires separate server

## Installation Guide

### For Development (Desktop/Laptop)

1. **Install Ollama:**
   ```bash
   # macOS
   brew install ollama

   # Linux
   curl -fsSL https://ollama.com/install.sh | sh
   ```

2. **Pull vision model:**
   ```bash
   ollama pull moondream
   ```

3. **Install Python packages:**
   ```bash
   pip install -r requirements.txt

   # For Diffusers support:
   pip install torch diffusers transformers accelerate
   ```

### For Raspberry Pi 5

1. **Install Ollama:**
   ```bash
   curl -fsSL https://ollama.com/install.sh | sh
   ```

2. **Pull smallest vision model:**
   ```bash
   ollama pull moondream
   ```

3. **Install OnnxStream for image gen:**
   ```bash
   git clone https://github.com/vitoplantamura/OnnxStream
   cd OnnxStream
   # Follow build instructions
   ```

### For Raspberry Pi Zero 2 W

**NOT RECOMMENDED** for this project due to:
- Image generation takes 45+ minutes per image
- Insufficient RAM for full pipeline
- Better suited for vision-only projects

If you must use Pi Zero 2 W:
- Skip local image generation
- Use cloud API calls (defeats "trapped AI" concept)
- Or make it vision-only with text display

## Model Comparison

| Model | Size | Speed (Pi 5) | Quality | Best For |
|-------|------|--------------|---------|----------|
| **Vision: Moondream 0.5B** | 479MB | 8-10s | Good | Production device |
| **Vision: Moondream2** | 2.84GB | 22-25s | Better | Development |
| **Image: Segmind Vega** | 3.29GB | 45s | Good | Production |
| **Image: OnnxStream** | Varies | 3min | Fair | Pure autonomy |
| **Image: SD 1.5** | 4-7GB | 60-90s | Best | Desktop only |

## Power Consumption Estimates

Based on Raspberry Pi 5:

| Operation | Power Draw | Time | Energy |
|-----------|-----------|------|--------|
| Idle (sleep) | 0.01W | - | - |
| Motion detection | 2W | 5s | 0.003Wh |
| Vision (Moondream 0.5B) | 5W | 10s | 0.014Wh |
| Image gen (Tiny-SD) | 9W | 45s | 0.112Wh |
| E-ink refresh | 3W | 2s | 0.001Wh |
| **Total per cycle** | - | ~62s | **~0.13Wh** |

With a 25Wh battery, you can generate ~190 images before depleting.

With 20Wh/day solar charging (good conditions), you can generate ~150 images/day.

**Realistic indoor solar**: 15Wh/day = ~115 images/day or 1 every 12 minutes.

## Optimization Tips

### For Faster Generation:
1. Reduce image size (384x384 instead of 512x512)
2. Reduce inference steps (15 instead of 20)
3. Use quantized models (INT8 instead of FP32)

### For Lower Power:
1. Increase motion cooldown (60s instead of 30s)
2. Skip unnecessary wake cycles
3. Disable USB ports when not in use
4. Underclock CPU when not generating

### For Better Quality:
1. Use full Stable Diffusion 1.5
2. Increase inference steps (30-50)
3. Use LLaVA for better emotion detection
4. Add LoRA for style consistency

## Download Links

- **Ollama**: https://ollama.com
- **Moondream**: https://ollama.com/library/moondream
- **Segmind Vega**: https://huggingface.co/segmind/tiny-sd
- **OnnxStream**: https://github.com/vitoplantamura/OnnxStream
- **Stable Diffusion WebUI**: https://github.com/AUTOMATIC1111/stable-diffusion-webui
