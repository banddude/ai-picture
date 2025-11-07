# AI Picture Frame - Project Plan

## Concept
A solar-powered magnetic fridge device with a camera, motion sensor, and e-ink display. When it detects motion, it captures an image, analyzes the emotional mood, and generates increasingly bizarre AI art based on a cumulative emotional narrative.

## Hardware Components (Recommended)
### For Production Device:
- **Raspberry Pi 5 (8GB)** - $80-90
  - Pi Zero 2 W cannot handle image generation in reasonable time (45+ min/image)
  - Pi 5 generates images in ~45 seconds with Tiny-SD
- **E-ink display (3.7" Waveshare)** - $30-40 (only uses power during refresh)
- **Pi Camera v3** - $25-30
- **PIR motion sensor** - $5
- **10-15W solar panel** - $25-35 (indoor solar yields 15-30Wh/day)
- **5,000mAh LiPo battery (25Wh)** - $30-40
- **MPP charge controller** - $20-30
- **Magnet for fridge mounting**
- **USB-C charging port (backup/primary)** - essential for reliability
- **Optional: Coral USB Accelerator** - $75 (70-100x faster vision inference)

**Total Cost: ~$330-450**

### Power Reality Check:
- One image generation: ~150Wh
- Indoor solar charging: 15-30Wh per day
- **Sustainable generation rate: 1-2 images per week on pure solar**
- With USB-C backup: 2-3 images per day
- Consider positioning as "slow AI art" rather than real-time responsive

## Software Architecture

### Core Loop
1. Motion detected → 30 second cooldown starts
2. Capture image from camera
3. Analyze image for emotion/mood using vision model
4. Generate prompt incorporating:
   - Previous emotional context
   - New detected emotion
   - Cumulative "story" thread
5. Generate bizarre/surreal image using local image generation
6. Display on e-ink screen
7. Store context for next iteration

### Models Used
- **Vision (Emotion Detection)**: Moondream 0.5B (375-479 MB, 512M parameters)
  - SMALLEST vision language model available
  - Optimized for Raspberry Pi and resource-constrained devices
  - Runtime memory: ~1GB (vs 10GB for Moondream2)
  - Processing time: 8-10 seconds per image
  - NOTE: Not yet on Ollama official, available on Hugging Face
  - Fallback: Moondream2 (2.84GB) on Ollama if 0.5B unavailable

- **Image Generation**: Segmind Vega (745M parameters) or KOALA-700M (700M)
  - Smallest practical image generation models
  - Segmind Vega: 0.86 sec for 1024x1024 (on GPU)
  - On Pi 5: ~45 seconds with Tiny-SD quantized version
  - NOTE: Ollama does NOT support image generation natively
  - Will use Hugging Face Diffusers or OnnxStream

### Design Decisions
- **Cumulative approach**: Each generation builds on previous emotions/themes
- **Local processing**: No cloud dependency, truly autonomous art piece
- **Emotional interpretation**: Captures "mood" and expresses it abstractly
- **Bizarre/surreal bias**: Prompts engineered to create unexpected, weird outputs

## Proof of Concept Goals
1. Simulate motion detection (manual trigger or test images)
2. Implement emotion detection from images
3. Build cumulative prompt generation system
4. Generate and save AI images locally
5. Create display simulation (save to output folder)
6. Test the "personality" of the system

## Technical Challenges
1. **Power management**: Solar charging indoors is weak, need efficient sleep modes
2. **Processing on Pi Zero**: May need to optimize or use faster hardware
3. **E-ink refresh rate**: Slow, but that's part of the aesthetic
4. **Image generation speed**: Need to balance quality vs. speed for battery life
5. **Storage**: Keeping context history without filling up storage

## Future Enhancements
- Web interface to view history
- Manual trigger button
- Settings adjustment (weirdness level, cooldown time)
- Export artwork to social media
- Multiple "personality" modes
- Learning from which images people interact with most
