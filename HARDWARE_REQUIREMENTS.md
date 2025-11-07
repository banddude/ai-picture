# Hardware Requirements Research Guide

This guide explains how to determine the hardware requirements for running the AI Picture Frame without buying a device first.

## Quick Start: Benchmark Your Mac

Run the included benchmark script to measure actual performance:

```bash
python benchmark.py --backend diffusers
```

This will measure:
- Vision model (Moondream) inference time
- Image generation (Stable Diffusion) time
- CPU and memory usage
- Full cycle estimates

## Approaches to Determine Requirements

### 1. Run Benchmarks on Your Current Mac

**Pros:**
- Most accurate for your specific workload
- Tests actual models and parameters you'll use
- Free, no additional hardware needed

**How to:**
```bash
# Full benchmark
python benchmark.py

# Skip vision if Ollama not running
python benchmark.py --skip-vision

# Skip generation if models not downloaded
python benchmark.py --skip-generation
```

The benchmark will output:
- System specs (CPU, RAM, OS)
- Vision inference time per image
- Image generation time per image
- Memory usage
- Estimated iterations per hour

### 2. Research Similar Single-Board Computers (SBCs)

Compare specs needed based on your Mac's performance:

#### Key Metrics to Compare:
- **CPU Performance**: Compare PassMark/Geekbench scores
- **RAM**: Minimum for both models loaded simultaneously
- **Storage**: Space for OS + models + generated images

#### Common SBC Options:

**Raspberry Pi 5 (8GB)**
- CPU: Quad-core Cortex-A76 @ 2.4GHz
- RAM: 8GB LPDDR4X
- Estimated cost: $80
- Pros: Low power, good community support
- Cons: ARM architecture may need model optimizations

**NVIDIA Jetson Nano**
- CPU: Quad-core ARM Cortex-A57 @ 1.43 GHz
- GPU: 128-core Maxwell
- RAM: 4GB LPDDR4
- Estimated cost: $100-150
- Pros: GPU acceleration, made for AI
- Cons: Older GPU architecture, limited RAM

**NVIDIA Jetson Orin Nano**
- CPU: 6-core Arm Cortex-A78AE
- GPU: 1024-core NVIDIA Ampere
- RAM: 8GB LPDDR5
- Estimated cost: $200-250
- Pros: Modern GPU, great for AI workloads
- Cons: Higher power consumption, more expensive

**Intel NUC / Mini PC**
- CPU: Intel N100/N305 or better
- RAM: 8-16GB DDR4/DDR5
- Estimated cost: $150-300
- Pros: x86 architecture, easy compatibility
- Cons: Higher power consumption

**Orange Pi 5 Plus**
- CPU: RK3588 8-core (4x A76 + 4x A55)
- RAM: 8GB/16GB options
- Estimated cost: $80-120
- Pros: Cheaper than Jetson, decent specs
- Cons: Less community support

### 3. Use Cloud Benchmarking Services

Test on cloud instances similar to target hardware:

#### AWS EC2 Instances
- **t4g.small** (ARM, 2 vCPU, 2GB RAM) - ~$0.02/hr
- **t4g.medium** (ARM, 2 vCPU, 4GB RAM) - ~$0.04/hr
- **a1.large** (ARM, 2 vCPU, 4GB RAM) - ~$0.05/hr

#### DigitalOcean Droplets
- **Basic Droplet** (1 vCPU, 1GB RAM) - ~$0.007/hr
- **Basic Droplet** (2 vCPU, 4GB RAM) - ~$0.03/hr

**How to test:**
1. Spin up instance matching target specs
2. Install dependencies
3. Run benchmark script
4. Destroy instance after testing
5. Total cost: < $1 for a few hours of testing

### 4. Check Model Requirements Directly

Research the models themselves:

#### Moondream Vision Model
- Model size: 1.7GB
- Architecture: Vision transformer
- Minimum RAM: 2GB (model only)
- Recommended RAM: 4GB (with overhead)
- CPU: Any modern multi-core (2+ cores)
- Inference time benchmarks available on Hugging Face

Research links:
- Hugging Face: https://huggingface.co/vikhyatk/moondream2
- Model card: Check "Model Details" section
- Community benchmarks: Search "moondream raspberry pi"

#### Stable Diffusion Tiny-SD
- Model size: ~150MB
- Architecture: Distilled Stable Diffusion
- Minimum RAM: 512MB (model only)
- Recommended RAM: 2GB (with overhead)
- CPU: Multi-core recommended for reasonable speed
- Inference time: Varies widely by hardware

Research links:
- Hugging Face: https://huggingface.co/segmind/tiny-sd
- Check "Files and versions" for model size
- Search "tiny-sd raspberry pi benchmark"

### 5. Community Research

Search for existing projects with similar requirements:

**Search terms:**
- "raspberry pi stable diffusion benchmark"
- "jetson nano moondream"
- "ollama raspberry pi 5 performance"
- "diffusers arm cpu benchmark"

**Forums to check:**
- Reddit: r/raspberry_pi, r/LocalLLaMA
- GitHub: Search for "raspberry pi" + model names
- Hugging Face forums
- NVIDIA Developer forums (for Jetson)

## Performance Scaling Guide

Based on your Mac benchmark results, estimate SBC performance:

### CPU Performance Ratio
If your Mac has 8 cores @ 3.0 GHz (Apple M1/M2):
- PassMark score: ~24,000 (multi-core)

Compare to target SBC:
- RPi 5: ~5,000 (multi-core) = 0.2x Mac speed
- Jetson Orin Nano: ~8,000 (multi-core) = 0.33x Mac speed
- Intel N100: ~6,000 (multi-core) = 0.25x Mac speed

**Estimated time multiplier:**
- If Mac takes 30s, RPi 5 might take 150s (5x slower)
- If Mac takes 30s, Jetson Orin might take 90s (3x slower)

### Memory Requirements
Calculate minimum RAM:
- Moondream model: 1.7GB
- Tiny-SD model: 0.15GB
- OS + Python + libraries: 1GB
- Flask + overhead: 0.5GB
- **Minimum total: 4GB**
- **Recommended: 8GB** (for comfort and future expansion)

## Practical Recommendations

### Option 1: Low Budget (~$80-120)
- **Raspberry Pi 5 (8GB)** or **Orange Pi 5 Plus (8GB)**
- Expect 2-5 minutes per iteration
- Good for proof-of-concept
- Low power consumption (~10W)

### Option 2: Balanced (~$150-250)
- **NVIDIA Jetson Orin Nano** or **Intel N100 Mini PC**
- Expect 1-3 minutes per iteration
- GPU acceleration (Jetson) or x86 compatibility (Intel)
- Medium power consumption (~15-25W)

### Option 3: Best Performance (~$200-400)
- **Intel NUC with discrete GPU** or **NVIDIA Jetson AGX Orin**
- Expect 30-60 seconds per iteration
- Near-Mac-like performance
- Higher power consumption (~30-50W)

## Power Consumption Considerations

For solar-powered deployment, calculate daily power budget:

### Example Calculation:
- Device power: 15W continuous
- Hours per day: 24
- Daily energy: 15W × 24h = 360Wh
- Solar panel needed (5 sun hours): 360Wh / 5h = 72W panel minimum
- Battery capacity (2 days backup): 360Wh × 2 = 720Wh battery

**Lower power = easier solar setup!**

## Next Steps

1. **Run benchmark on your Mac:**
   ```bash
   python benchmark.py --backend diffusers
   ```

2. **Note the key metrics:**
   - Vision inference time: _____ seconds
   - Image generation time: _____ seconds
   - Memory usage: _____ GB
   - Total cycle time: _____ seconds

3. **Research target hardware:**
   - Search for benchmarks of your chosen SBC
   - Calculate performance ratio
   - Estimate actual runtime

4. **Validate with cloud testing (optional):**
   - Spin up similar specs on AWS/DO
   - Run benchmark
   - Confirm estimates

5. **Make purchase decision:**
   - Balance cost vs performance
   - Consider power requirements for solar
   - Check compatibility with your webcam/display

## Useful Links

- **Benchmark databases:**
  - PassMark: https://www.cpubenchmark.net/
  - Geekbench: https://browser.geekbench.com/

- **SBC comparisons:**
  - Jeff Geerling's benchmarks: https://www.jeffgeerling.com/
  - Tom's Hardware SBC reviews: https://www.tomshardware.com/

- **Model documentation:**
  - Hugging Face: https://huggingface.co/
  - Ollama models: https://ollama.ai/library

- **Community forums:**
  - r/raspberry_pi: https://reddit.com/r/raspberry_pi
  - r/LocalLLaMA: https://reddit.com/r/LocalLLaMA
  - NVIDIA Developer Forums: https://forums.developer.nvidia.com/
