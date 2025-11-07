# Testing with Simulated Hardware Constraints

Your AI Picture Frame is now running with **Raspberry Pi 4 constraints**:
- **4 CPU cores** (limited from your Mac's full count)
- **4GB RAM** (memory limit enforced)
- **Resource monitoring** enabled

## What's Running

The server at http://localhost:5001 is running with:
- CPU affinity locked to 4 cores
- Memory limit set to 4GB
- Background monitor showing resource usage every 5 seconds

## How to Use

1. **Open browser**: http://localhost:5001
2. **Click "Capture & Generate"** button
3. **Watch the console** for resource usage:
   ```
   [MONITOR] CPU: 45.2% | Memory: 2.34GB (2400MB)
   ```

## What to Look For

### Good Signs:
- Memory stays under 4GB
- Generation completes successfully
- CPU usage is reasonable (50-100%)
- No crashes or errors

### Warning Signs:
- Memory approaching 4GB limit
- Very slow performance (> 5 minutes per iteration)
- Out of memory errors
- Process crashes

## Test Profiles

You can test different hardware configurations:

```bash
# Raspberry Pi 4 (default)
python test_constrained.py --profile rpi4 --backend diffusers --monitor

# Low-end device (2 cores, 4GB RAM)
python test_constrained.py --profile lowend --backend diffusers --monitor

# Minimal device (2 cores, 2GB RAM)
python test_constrained.py --profile minimal --backend diffusers --monitor
```

## Interpreting Results

### Your Mac (unconstrained):
- Generation time: ~20-30 seconds
- Memory usage: ~2-3GB

### Expected RPi 4 (constrained):
- Generation time: Will show actual timing under constraints
- Memory usage: Should stay under 4GB
- Performance: Expect 2-5x slower than Mac

## Optimizations if Too Slow

If performance is unacceptable, try:

1. **Reduce image size**:
   - Change 96x96 to 64x64 in `modules/image_gen.py`

2. **Reduce steps**:
   - Change 20 steps to 10 in `modules/image_gen.py`

3. **Use smaller model**:
   - Try `segmind/small-sd` instead of `tiny-sd`

## Stop Testing

```bash
# Find and kill the process
lsof -ti:5001 | xargs kill -9
```

## Current Test Running

Shell ID: 74c2ec
Profile: Raspberry Pi 4 (4 cores, 4GB RAM)
Monitoring: Enabled
Port: 5001

Watch output:
```bash
# In another terminal
tail -f /tmp/ai-picture-test.log
```
