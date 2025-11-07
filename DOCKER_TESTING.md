# Docker Testing Guide

Test your AI Picture Frame in simulated hardware environments without buying devices.

## Quick Start

### Test with Raspberry Pi 4 Specs (4GB RAM, 4 cores)

```bash
docker-compose up rpi4-sim
```

Open browser to: http://localhost:5001

### Run Benchmark Only

```bash
docker-compose --profile benchmark up benchmark
```

### Test Multiple Configurations

```bash
# Low-end device (2 cores, 4GB RAM)
docker-compose --profile lowend up low-end-sim

# Minimal device (2 cores, 2GB RAM)
docker-compose --profile minimal up minimal-sim
```

## Available Configurations

### rpi4-sim (Default)
- **Specs**: 4 cores, 4GB RAM
- **Simulates**: Raspberry Pi 4 (most common model)
- **Port**: 5001
- **Command**: `docker-compose up rpi4-sim`

### low-end-sim
- **Specs**: 2 cores, 4GB RAM
- **Simulates**: Budget SBC devices
- **Port**: 5002
- **Command**: `docker-compose --profile lowend up low-end-sim`

### minimal-sim
- **Specs**: 2 cores, 2GB RAM (very tight!)
- **Simulates**: Minimal viable device
- **Port**: 5003
- **Command**: `docker-compose --profile minimal up minimal-sim`

### benchmark
- **Specs**: 4 cores, 8GB RAM
- **Purpose**: Run performance benchmarks
- **Command**: `docker-compose --profile benchmark up benchmark`

## What Gets Tested

Each container runs with:
- CPU and memory limits enforced by Docker
- Your actual AI models (Moondream + Stable Diffusion)
- Real inference times under constrained resources
- Same code that will run on the actual device

## Monitoring Performance

Watch the container logs for:
- Model loading time
- Image generation time (per iteration)
- Memory warnings or errors
- Overall responsiveness

```bash
# Follow logs
docker-compose logs -f rpi4-sim

# Check resource usage
docker stats ai-picture-rpi4
```

## Stopping Containers

```bash
# Stop all
docker-compose down

# Stop specific profile
docker-compose --profile lowend down
```

## Interpreting Results

### If it works smoothly:
- Generation completes without errors
- Memory stays within limits
- Times are acceptable (< 5 minutes per iteration)
- ✅ The target device will likely work

### If it struggles:
- Out of memory errors
- Generation times > 5 minutes
- Container crashes or freezes
- ❌ Consider more powerful hardware

### Memory Issues?
- Reduce image size (64x64 instead of 96x96)
- Reduce steps (10 instead of 20)
- Use smaller model variant
- Add swap space on actual device

## Building the Image

First time only:

```bash
docker-compose build
```

## Tips

1. **Start with rpi4-sim** - Most realistic for common use case
2. **Monitor docker stats** - Watch actual resource usage
3. **Test full cycles** - Let it run through multiple iterations
4. **Compare to your Mac** - How much slower is it?
5. **Try the benchmark** - Get exact numbers for comparison

## Next Steps

After testing:
1. Note the performance metrics
2. Decide if acceptable for your use case
3. Choose target hardware accordingly
4. Consider optimizations if needed

## Troubleshooting

**Docker not installed?**
```bash
# macOS
brew install docker docker-compose
```

**Models not downloading?**
- Ensure internet connection
- First run will download ~2GB of models
- Be patient, can take 10-20 minutes

**Port already in use?**
```bash
# Kill existing process
lsof -ti:5001 | xargs kill -9
```
