# Hardware Build Guide

## Bill of Materials

### Core Components

| Component | Model | Price | Notes |
|-----------|-------|-------|-------|
| **Compute** | Raspberry Pi 5 (8GB) | $80 | Required for image generation |
| **Display** | Waveshare 3.7" E-ink | $35 | Low power, good for art |
| **Camera** | Pi Camera Module 3 | $25 | Or compatible USB webcam |
| **Motion Sensor** | PIR Motion Sensor HC-SR501 | $5 | Adjustable sensitivity |
| **Solar Panel** | 6V 3W Solar Panel | $20 | Or 10-15W for better charging |
| **Battery** | 3.7V 5000mAh LiPo | $25 | 25Wh capacity |
| **Charge Controller** | Adafruit MPP Solar Charger | $25 | With battery protection |
| **Power Supply** | 5V USB-C PD | $15 | Backup charging |
| **Magnet** | Neodymium Disc (1" x 1/4") | $8 | Strong fridge magnet |
| **Case** | Custom 3D printed | $10 | Or laser-cut acrylic |
| **Wiring/Misc** | Headers, cables, etc. | $15 | |

**Total: ~$263 (without optional accelerator)**

### Optional Components

| Component | Price | Benefit |
|-----------|-------|---------|
| Coral USB Accelerator | $75 | 70-100x faster vision inference |
| Larger battery (10Ah) | $20 | 2x runtime |
| Bigger solar panel (20W) | $30 | 2x charging rate |
| Temperature sensor | $5 | Adaptive power management |

## Wiring Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                       Solar Panel (6V 3W)                    │
│                                                              │
└──────────────────────────┬───────────────────────────────────┘
                           │
                           ↓
         ┌─────────────────────────────────────┐
         │     MPP Solar Charge Controller     │
         │  (with Battery Management System)   │
         └────────┬──────────────────┬──────────┘
                  │                  │
        [Battery] │                  │ [USB-C Backup]
                  ↓                  ↓
         ┌────────────────────────────────────┐
         │         LiPo Battery                │
         │         3.7V 5000mAh                │
         └──────────────┬─────────────────────┘
                        │
                        ↓ (5V regulated)
         ┌──────────────────────────────────────────┐
         │        Raspberry Pi 5 (8GB)              │
         │                                          │
         │  GPIO Pins:                              │
         │  ├─ Pin 17 → PIR Sensor (Signal)        │
         │  ├─ Pin 2  → E-ink Display (VCC)        │
         │  ├─ Pins 19,21,23,24 → E-ink (SPI)      │
         │  └─ USB-C → Optional Coral TPU          │
         │                                          │
         │  Camera Port:                            │
         │  └─ CSI Cable → Pi Camera Module 3      │
         └──────────────────────────────────────────┘
                        │
        ┌───────────────┴───────────────┐
        ↓                               ↓
┌───────────────┐              ┌─────────────────┐
│  PIR Sensor   │              │  E-ink Display   │
│  HC-SR501     │              │  3.7" 480x280    │
│               │              │                  │
│  VCC → 5V     │              │  VCC → 3.3V      │
│  GND → GND    │              │  GND → GND       │
│  OUT → GPIO17 │              │  DIN → MOSI      │
└───────────────┘              │  CLK → SCLK      │
                               │  CS  → CE0       │
                               │  DC  → GPIO25    │
                               │  RST → GPIO17    │
                               │  BUSY → GPIO24   │
                               └──────────────────┘
```

## Assembly Instructions

### Step 1: Prepare Raspberry Pi

1. **Flash OS:**
   ```bash
   # Use Raspberry Pi Imager
   # Choose: Raspberry Pi OS Lite (64-bit)
   # Enable SSH in advanced settings
   ```

2. **Initial Setup:**
   ```bash
   sudo apt update
   sudo apt upgrade -y
   sudo apt install python3-pip git -y
   ```

3. **Enable Interfaces:**
   ```bash
   sudo raspi-config
   # Interface Options → Camera → Enable
   # Interface Options → SPI → Enable
   # Interface Options → I2C → Enable (if using Coral)
   ```

### Step 2: Connect E-ink Display

1. **Wiring (Waveshare 3.7"):**
   ```
   E-ink  →  Pi Pin
   VCC    →  3.3V (Pin 1)
   GND    →  GND (Pin 6)
   DIN    →  MOSI (Pin 19)
   CLK    →  SCLK (Pin 23)
   CS     →  CE0 (Pin 24)
   DC     →  GPIO25 (Pin 22)
   RST    →  GPIO17 (Pin 11)
   BUSY   →  GPIO24 (Pin 18)
   ```

2. **Test Display:**
   ```bash
   git clone https://github.com/waveshare/e-Paper
   cd e-Paper/RaspberryPi_JetsonNano/python/examples
   python3 epd_3in7_test.py
   ```

### Step 3: Connect Camera

1. **Physical Connection:**
   - Open Pi camera port (lift black clip)
   - Insert ribbon cable (blue side toward USB ports)
   - Press down clip to secure

2. **Test Camera:**
   ```bash
   libcamera-hello --list-cameras
   libcamera-jpeg -o test.jpg
   ```

### Step 4: Connect PIR Sensor

1. **Wiring:**
   ```
   PIR      →  Pi Pin
   VCC      →  5V (Pin 2)
   GND      →  GND (Pin 6)
   OUT      →  GPIO17 (Pin 11)
   ```

2. **Adjust Sensitivity:**
   - Turn potentiometer on PIR to adjust range
   - Turn delay potentiometer to minimum (we handle cooldown in software)

3. **Test Sensor:**
   ```python
   import RPi.GPIO as GPIO
   import time

   PIR_PIN = 17
   GPIO.setmode(GPIO.BCM)
   GPIO.setup(PIR_PIN, GPIO.IN)

   while True:
       if GPIO.input(PIR_PIN):
           print("Motion detected!")
       time.sleep(0.1)
   ```

### Step 5: Power System

1. **Battery Setup:**
   - Connect LiPo battery to charge controller BAT terminals
   - **IMPORTANT**: Check polarity! Red=+, Black=-

2. **Solar Panel:**
   - Connect solar panel to charge controller SOLAR terminals
   - Test in sunlight: check charging LED

3. **Pi Power:**
   - Connect charge controller 5V OUT to Pi USB-C
   - Or use buck converter to step down to 5V

4. **USB-C Backup:**
   - Keep USB-C port accessible for manual charging
   - Consider adding a toggle switch to select power source

### Step 6: Software Installation

1. **Clone Project:**
   ```bash
   cd ~
   git clone [your-repo] ai-picture
   cd ai-picture
   ```

2. **Install Dependencies:**
   ```bash
   pip3 install -r requirements.txt
   ```

3. **Install Ollama:**
   ```bash
   curl -fsSL https://ollama.com/install.sh | sh
   ollama pull moondream
   ```

4. **Install Image Generation:**
   ```bash
   # Option A: OnnxStream (recommended for Pi)
   git clone https://github.com/vitoplantamura/OnnxStream
   cd OnnxStream
   # Follow build instructions

   # Option B: Diffusers (slower but easier)
   pip3 install torch diffusers transformers accelerate
   ```

5. **Configure:**
   ```bash
   cp .env.example .env
   nano .env  # Adjust settings
   ```

### Step 7: E-ink Display Integration

Create display driver wrapper:

```python
# modules/display.py
from waveshare_epd import epd3in7
from PIL import Image

class EinkDisplay:
    def __init__(self):
        self.epd = epd3in7.EPD()
        self.epd.init()
        self.width = 280
        self.height = 480

    def display_image(self, image_path):
        img = Image.open(image_path)
        img = img.resize((self.width, self.height))
        # Convert to grayscale
        img = img.convert('L')
        self.epd.display(self.epd.getbuffer(img))

    def clear(self):
        self.epd.Clear()

    def sleep(self):
        self.epd.sleep()
```

### Step 8: Auto-start on Boot

1. **Create systemd service:**
   ```bash
   sudo nano /etc/systemd/system/ai-picture.service
   ```

2. **Service file:**
   ```ini
   [Unit]
   Description=AI Picture Frame
   After=network.target

   [Service]
   Type=simple
   User=pi
   WorkingDirectory=/home/pi/ai-picture
   ExecStart=/usr/bin/python3 /home/pi/ai-picture/main.py --auto --backend diffusers
   Restart=always
   RestartSec=10

   [Install]
   WantedBy=multi-user.target
   ```

3. **Enable service:**
   ```bash
   sudo systemctl enable ai-picture
   sudo systemctl start ai-picture
   ```

### Step 9: Enclosure

1. **Design Considerations:**
   - Front: Clear acrylic over e-ink display
   - Top: Solar panel mount (facing up when on fridge)
   - Back: Strong neodymium magnet
   - Side: USB-C port access, power LED
   - Camera: Small hole in front
   - PIR: Small hole in front or side

2. **3D Print Files** (to be created):
   - `enclosure_front.stl` - Display bezel
   - `enclosure_back.stl` - Main housing
   - `enclosure_top.stl` - Solar panel mount
   - `magnet_holder.stl` - Magnet retention

3. **Assembly:**
   - Mount Pi on standoffs inside enclosure
   - Hot glue magnet in recessed holder
   - Mount e-ink display to front panel
   - Position camera and PIR facing forward
   - Route solar panel cable through top
   - Seal with screws or snap-fit design

## Power Management

### Optimizing Battery Life

1. **Enable Deep Sleep:**
   ```python
   # In main.py, between motion events:
   os.system("sudo systemctl suspend")  # Wake on GPIO interrupt
   ```

2. **Disable Unused Peripherals:**
   ```bash
   # Disable HDMI
   sudo /opt/vc/bin/tvservice -o

   # Disable unused USB ports
   echo '1-1' | sudo tee /sys/bus/usb/devices/usb1/1-1/remove
   ```

3. **CPU Throttling:**
   ```bash
   # Add to /boot/config.txt
   arm_freq=800  # Underclock when idle
   ```

### Solar Charging Tips

1. **Placement:**
   - Position top panel toward overhead light
   - Avoid shadows from magnets/objects
   - Kitchen/living room better than bedroom

2. **Seasonal Adjustment:**
   - Winter: Reduce generation frequency
   - Summer: Can generate more often

3. **Battery Protection:**
   - Don't let battery drop below 20%
   - Don't overcharge above 90%
   - Store at 50% if unused for weeks

## Testing & Calibration

### Step 1: Test Without Battery
```bash
# Power from USB-C only
python3 main.py --mock --iterations 3
```

### Step 2: Test Vision System
```bash
# With Ollama running
python3 main.py --backend mock --test-images test_images --iterations 2
```

### Step 3: Test Image Generation
```bash
# Full pipeline
python3 main.py --backend diffusers --test-images test_images --iterations 1
```

### Step 4: Measure Power Draw
```bash
# Use USB power meter on USB-C input
# Record idle, vision, and generation power
```

### Step 5: Test Solar Charging
```bash
# Place under bright light
# Monitor charging LED
# Check battery voltage increase
```

### Step 6: Long-term Test
```bash
# Run for 24 hours
# Monitor generations per day
# Check battery doesn't deplete
```

## Troubleshooting

### Display Issues
- **Blank screen**: Check SPI enabled, verify wiring
- **Partial update**: Increase SPI speed in config
- **Ghosting**: Full clear before each update

### Camera Issues
- **"Camera not detected"**: Check ribbon cable connection
- **Poor image quality**: Adjust focus ring, clean lens
- **Timeout errors**: Increase camera warm-up time

### Power Issues
- **Won't turn on**: Check battery voltage, verify connections
- **Shuts down randomly**: Battery too small, increase capacity
- **Won't charge**: Check solar panel polarity, test in sunlight

### PIR Sensor Issues
- **Constant triggering**: Reduce sensitivity, increase cooldown
- **Not triggering**: Check wiring, test with multimeter
- **False positives**: Shield from air vents, heaters

### Software Issues
- **Ollama timeout**: Increase timeout in vision.py
- **Out of memory**: Reduce image size, use smaller model
- **Generation too slow**: Use mock backend for testing

## Maintenance

### Daily
- Check battery level
- Verify generations are occurring

### Weekly
- Clean solar panel surface
- Clean camera lens
- Check generated images quality

### Monthly
- Update software: `git pull && pip install -r requirements.txt`
- Full battery cycle (drain to 20%, charge to 90%)
- Backup context.json history

### Yearly
- Replace battery (LiPo degrades)
- Deep clean all components
- Update models to newer versions

## Safety Warnings

⚠️ **Battery Safety**:
- LiPo batteries can catch fire if damaged
- Never puncture or short-circuit
- Use charge controller with protection
- Monitor for swelling or heat

⚠️ **Electrical Safety**:
- Double-check polarity before connecting
- Use appropriate gauge wire (22 AWG minimum)
- Insulate all exposed connections
- Keep away from water

⚠️ **Magnet Safety**:
- Strong magnets can pinch skin
- Keep away from pacemakers
- Can damage credit cards, hard drives
- Securely mount to prevent falling

## Upgrades & Modifications

### Performance Upgrade
- Swap Pi 5 → Jetson Nano (better GPU)
- Add heatsink and fan for sustained load
- Use NVMe SSD for faster model loading

### Display Upgrade
- Larger e-ink display (7.5" or 10.3")
- Color e-ink (ACeP, slower refresh)
- OLED display (higher power, better quality)

### Power Upgrade
- 20W solar panel + 10Ah battery
- Grid-tied with battery backup
- USB-PD charging (faster backup charge)

### Interaction Upgrade
- Touch sensors for manual trigger
- Buttons to adjust weirdness level
- WiFi for remote viewing/control
- Bluetooth speaker for audio output
