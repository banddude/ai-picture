# Project Architecture

## Directory Structure

```
ai-picture/
├── main.py                    # Main application entry point
├── requirements.txt           # Python dependencies
├── .env                       # Environment configuration
├── .env.example              # Environment template
│
├── modules/                   # Core application modules
│   ├── __init__.py
│   ├── context.py            # Emotional context persistence
│   ├── motion.py             # Motion detection & camera simulation
│   ├── vision.py             # Emotion detection using Moondream
│   ├── prompt_gen.py         # Bizarre prompt generation
│   └── image_gen.py          # Image generation interfaces
│
├── output/                    # Generated images (created at runtime)
├── test_images/              # Sample images for testing (user-created)
├── context.json              # Emotional history (created at runtime)
│
└── docs/
    ├── README.md             # Project overview & setup
    ├── QUICKSTART.md         # Quick start guide
    ├── PROJECT_PLAN.md       # Detailed project plan & hardware specs
    ├── MODELS.md             # Model information & installation
    └── ARCHITECTURE.md       # This file
```

## Component Flow

```
┌─────────────────────────────────────────────────────────────┐
│                      MAIN APPLICATION                        │
│                        (main.py)                             │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       ├─> [1] Motion Detection
                       │    ├── MotionDetector (cooldown logic)
                       │    └── CameraSimulator (capture/test images)
                       │         │
                       │         └─> IMAGE CAPTURED
                       │                   ↓
                       ├─> [2] Emotion Detection
                       │    └── EmotionDetector (Moondream vision)
                       │         │
                       │         └─> EMOTION DATA
                       │                   ↓
                       ├─> [3] Context Management
                       │    └── EmotionalContext
                       │         ├── Add emotion to history
                       │         ├── Update theme if needed
                       │         ├── Increase weirdness
                       │         └─> EMOTIONAL SUMMARY
                       │                   ↓
                       ├─> [4] Prompt Generation
                       │    └── BizarrePromptGenerator
                       │         ├── Core concept (mood + theme)
                       │         ├── Transformation (trajectory)
                       │         ├── Environment (atmosphere)
                       │         └─> SURREAL PROMPT
                       │                   ↓
                       └─> [5] Image Generation
                            └── ImageGenerator
                                 ├── MockImageGenerator (testing)
                                 ├── StableDiffusionAPI (via WebUI)
                                 └── DiffusersGenerator (direct)
                                      │
                                      └─> GENERATED IMAGE
                                               ↓
                                        [Display on e-ink]
```

## Module Details

### 1. modules/context.py - EmotionalContext

**Purpose**: Manages cumulative emotional narrative

**Key Methods**:
- `add_emotion(emotion_data)` - Add new observation to history
- `update_theme(new_theme)` - Evolve the artistic theme
- `increase_weirdness()` - Gradually amplify surrealism
- `get_emotional_summary()` - Generate text summary of journey
- `get_recent_emotions(n)` - Retrieve last N emotions

**Data Structure**:
```json
{
  "history": [
    {
      "timestamp": "2025-11-05T...",
      "mood": "peaceful",
      "energy": "low",
      "atmosphere": "warm",
      "raw_description": "..."
    }
  ],
  "current_theme": "awakening",
  "weirdness_level": 3.5,
  "generation_count": 7,
  "emotional_trajectory": ["peaceful", "tense", "melancholic"]
}
```

### 2. modules/motion.py - Motion & Camera

**Components**:
- `MotionDetector` - Cooldown management
- `CameraSimulator` - Test mode or real camera
- `MotionTrigger` - Combined interface

**Key Features**:
- 30-second cooldown between captures
- Test mode cycles through provided images
- Production mode placeholder for Pi Camera

### 3. modules/vision.py - Emotion Detection

**Purpose**: Analyze images to extract emotional content

**Key Methods**:
- `analyze_image(path)` - Full emotional analysis
- `get_emotional_interpretation(path)` - One-sentence summary

**Extraction Process**:
1. Encode image to base64
2. Send to Moondream via Ollama API
3. Parse response for:
   - Mood (peaceful, tense, melancholic, etc.)
   - Energy (high, low, neutral)
   - Atmosphere (warm, cold, chaotic, etc.)
   - Objects/subjects present

**Mock Mode**: `MockEmotionDetector` cycles through emotions for testing

### 4. modules/prompt_gen.py - Bizarre Prompts

**Purpose**: Generate increasingly surreal prompts based on context

**Prompt Layers**:
1. **Core Concept**: Surreal object + action + theme
   - "melting clocks slowly dissolving into consciousness emerging from void"

2. **Transformation**: Emotional trajectory
   - "transitioning from peaceful to tense"

3. **Environment**: Atmosphere-based space
   - "within fractal dimensions, still, suffused with warmth"

4. **Style Modifier** (weirdness ≥ 3):
   - "in the style of a fever dream"

5. **Weirdness Amplification** (weirdness ≥ 6):
   - "reality bending at the edges, causality flowing backwards"

**Theme Evolution**:
- Every 5 generations, theme evolves based on emotional patterns
- Themes: awakening → transformation → chaos → order → decay → rebirth

### 5. modules/image_gen.py - Image Generation

**Backends**:

1. **MockImageGenerator**: Colored rectangles with text (testing)
2. **StableDiffusionAPI**: Connects to Automatic1111 WebUI
3. **DiffusersGenerator**: Direct Hugging Face Diffusers

**Configuration**:
- Default size: 512x512 (adjustable)
- Steps: 20 (balance speed/quality)
- Negative prompt: "ugly, blurry, low quality, distorted"

## Data Flow Example

```
[Motion Detected]
      ↓
[Capture: kitchen.jpg]
      ↓
[Vision Analysis]
  → mood: "peaceful"
  → energy: "low"
  → atmosphere: "warm"
  → description: "A quiet kitchen scene with soft lighting..."
      ↓
[Context Update]
  → Add to history
  → emotional_trajectory: ["tense", "melancholic", "peaceful"]
  → weirdness_level: 4.5 → 5.0
  → theme: "transformation"
      ↓
[Prompt Generation]
  → Core: "crystalline moths and liquid mirrors gently emerging from metamorphosis in progress"
  → Transform: "transitioning from melancholic to peaceful"
  → Environment: "within temporal crossroads, still, suffused with warmth"
  → Style: "rendered in emotional static"
  → Full: "crystalline moths and liquid mirrors gently emerging from metamorphosis in progress, transitioning from melancholic to peaceful, within temporal crossroads, still, suffused with warmth, rendered in emotional static | surreal art, dreamlike, bizarre, emotionally evocative, highly detailed"
      ↓
[Image Generation]
  → Backend generates surreal artwork
  → Saves to: output/generated_20251105_173042.png
      ↓
[Display on E-ink]
  → Update screen (production)
  → Wait for next motion event
```

## Configuration

### Environment Variables (.env)

```bash
OLLAMA_HOST=http://localhost:11434    # Ollama API endpoint
VISION_MODEL=moondream                # Vision model name
MOTION_COOLDOWN_SECONDS=30            # Cooldown between captures
OUTPUT_DIR=./output                   # Generated images directory
CONTEXT_FILE=./context.json           # Emotional history file
```

### Command Line Arguments

```bash
--test-images PATH    # Use test images instead of camera
--mock               # Use mock vision & generation
--backend TYPE       # Image generator: mock/api/diffusers
--iterations N       # Number of runs (-1 = infinite)
--auto              # Non-interactive mode
--reset-context     # Clear emotional history
```

## Extension Points

### Adding New Emotion Categories

Edit `modules/vision.py`:
```python
mood_keywords = {
    "your_new_mood": ["keyword1", "keyword2"],
    # ...
}
```

### Adding New Surreal Elements

Edit `modules/prompt_gen.py`:
```python
self.surreal_objects = [
    "your new bizarre object",
    # ...
]
```

### Adding New Image Generation Backend

Edit `modules/image_gen.py`:
```python
class YourBackend(ImageGenerator):
    def generate(self, prompt, output_path=None):
        # Implementation
        return output_path

# Register in create_generator()
backends = {
    "your_backend": YourBackend,
    # ...
}
```

### Adding Real Camera Support

Edit `modules/motion.py`:
```python
def _capture_from_camera(self, output_path):
    from picamera2 import Picamera2
    camera = Picamera2()
    camera.start()
    camera.capture_file(output_path)
    camera.stop()
    return output_path
```

### Adding Real PIR Sensor

Edit `modules/motion.py`:
```python
import RPi.GPIO as GPIO

class MotionDetector:
    def __init__(self, pir_pin=17, cooldown_seconds=30):
        GPIO.setmode(GPIO.BCM)
        GPIO.setup(pir_pin, GPIO.IN)
        self.pir_pin = pir_pin
        # ...

    def detect_motion(self):
        return GPIO.input(self.pir_pin) == GPIO.HIGH
```

## Testing Strategy

### Unit Testing
```bash
# Test individual modules
python -c "from modules.context import EmotionalContext; c = EmotionalContext('test.json'); c.add_emotion({'mood':'peaceful','energy':'low','atmosphere':'warm'}); print(c.get_emotional_summary())"
```

### Integration Testing
```bash
# Test full pipeline with mocks
python main.py --mock --auto --iterations 5
```

### Hardware Testing
```bash
# Test with real vision model
python main.py --backend mock --test-images test_images --auto --iterations 3
```

## Performance Considerations

### Memory Usage
- Moondream 0.5B: ~1GB RAM
- Tiny-SD: ~2-3GB RAM
- **Total**: 4-5GB RAM minimum (recommend 8GB)

### Processing Time (Raspberry Pi 5)
- Motion detection: <1s
- Emotion analysis: 8-10s
- Prompt generation: <1s
- Image generation: 45s
- **Total**: ~55-60s per cycle

### Storage
- Context file: <1MB
- Each generated image: 0.5-2MB
- Daily storage (100 images): 50-200MB

## Future Enhancements

1. **Web Interface**: View history & stats
2. **Manual Triggers**: Button to force generation
3. **Personality Modes**: Different weirdness profiles
4. **Social Integration**: Auto-post to Instagram
5. **Learning**: Adjust based on interactions
6. **Multi-device**: Sync context across devices
7. **Voice Output**: Speak emotional summaries
8. **Video Mode**: Animated transitions
