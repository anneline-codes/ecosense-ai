# EcoSense AI — Raspberry Pi 5 Deployment Guide

Complete step-by-step instructions for deploying EcoSense AI on a Raspberry Pi 5.

---

## Table of Contents

1. [Hardware Requirements](#hardware-requirements)
2. [Raspberry Pi OS Setup](#raspberry-pi-os-setup)
3. [Transferring the Project](#transferring-the-project)
4. [Installing Dependencies](#installing-dependencies)
5. [Model Download and Verification](#model-download-and-verification)
6. [Camera Setup and Testing](#camera-setup-and-testing)
7. [Running Your First Detection](#running-your-first-detection)
8. [Performance Benchmarking](#performance-benchmarking)
9. [Troubleshooting](#troubleshooting)

---

## Hardware Requirements

### Essential

- **Raspberry Pi 5** (8 GB or 16 GB RAM recommended)
- **microSD card** (32 GB minimum, Class 10 or UHS-I)
- **Power supply** (official Raspberry Pi 27W USB-C power supply)
- **Camera module:**
  - **Option A:** Raspberry Pi Camera Module 3 (12MP, recommended)
  - **Option B:** USB webcam (640×480 minimum resolution)
- **Internet connection** (for initial setup only — WiFi or Ethernet)

### Optional but Recommended

- **Active cooling** (heatsink + fan or official Active Cooler)
- **Case** with camera mount
- **Monitor, keyboard, mouse** (for initial setup — can use SSH after)

---

## Raspberry Pi OS Setup

### Step 1: Flash Raspberry Pi OS

1. **Download Raspberry Pi Imager:**
   - Windows/Mac/Linux: https://www.raspberrypi.com/software/

2. **Flash the OS:**
   - Insert microSD card into your computer
   - Open Raspberry Pi Imager
   - Choose OS: **Raspberry Pi OS (64-bit)** (recommended for Python 3.11+)
   - Choose Storage: Select your microSD card
   - Click **Settings** (gear icon):
     - Set hostname: `ecosense-pi`
     - Enable SSH (use password authentication or SSH keys)
     - Set username: `pi` and password: (your choice)
     - Configure WiFi if needed
   - Click **Write**

3. **Boot the Pi:**
   - Insert microSD card into Raspberry Pi 5
   - Connect power
   - Wait 1-2 minutes for first boot

### Step 2: Connect via SSH (Optional)

If you're using SSH instead of monitor/keyboard:

**From Windows (PowerShell):**
```powershell
ssh pi@ecosense-pi.local
# Or use the IP address if .local doesn't work:
ssh pi@192.168.1.XXX
```

**From Mac/Linux:**
```bash
ssh pi@ecosense-pi.local
```

### Step 3: Update System

```bash
sudo apt update
sudo apt upgrade -y
```

This may take 10-15 minutes.

---

## Transferring the Project

You have **three options** for getting the project onto the Raspberry Pi:

### Option A: Git Clone (Recommended if you're using Git)

**On your Raspberry Pi:**

```bash
cd ~
git clone https://github.com/YOUR_USERNAME/ecosense-ai.git
# Or if you're using a different Git host, use that URL
cd ecosense-ai
```

### Option B: Transfer via SCP (If not using Git)

**From your Windows computer** (where the project is located):

1. Open PowerShell in the project directory:
   ```powershell
   cd "C:\Users\Anne Line\Documents\akazi\COPED\AI\ecosense-ai"
   ```

2. Transfer to Raspberry Pi:
   ```powershell
   scp -r . pi@ecosense-pi.local:~/ecosense-ai
   ```

   Or using the IP address:
   ```powershell
   scp -r . pi@192.168.1.XXX:~/ecosense-ai
   ```

This will copy the entire project to `/home/pi/ecosense-ai` on the Raspberry Pi.

### Option C: USB Drive Transfer

1. Copy the `ecosense-ai` folder to a USB drive on your Windows computer
2. Insert the USB drive into the Raspberry Pi
3. Mount and copy:
   ```bash
   # Find the USB drive
   lsblk
   
   # Mount it (replace sdX1 with your drive)
   sudo mount /dev/sda1 /mnt
   
   # Copy to home directory
   cp -r /mnt/ecosense-ai ~/ecosense-ai
   
   # Unmount
   sudo umount /mnt
   ```

**Verify the transfer:**
```bash
cd ~/ecosense-ai
ls -la
```

You should see: `src/`, `tests/`, `scripts/`, `README.md`, etc.

---

## Installing Dependencies

### Step 1: Install Python 3.11+ (if not already installed)

```bash
# Check Python version
python3 --version
```

Raspberry Pi OS (64-bit, latest) comes with Python 3.11+. If you have an older version, upgrade:

```bash
sudo apt install python3.11 python3.11-venv python3-pip -y
```

### Step 2: Create Virtual Environment

```bash
cd ~/ecosense-ai

# Create venv
python3 -m venv .venv

# Activate it
source .venv/bin/activate

# Your prompt should now show (.venv)
```

### Step 3: Upgrade pip

```bash
pip install --upgrade pip
```

### Step 4: Install Core Dependencies

```bash
# Install the package with core dependencies
pip install -e .
```

This installs: `pydantic`, `numpy`, `pillow`.

### Step 5: Install Vision Dependencies

**This is the big download** (~300-500 MB total). Make sure you have a stable internet connection.

```bash
pip install opencv-python-headless ultralytics
```

**What happens:**
- `opencv-python-headless` (~50 MB) — Image processing, no GUI components
- `ultralytics` (~30 MB) — YOLOv8 framework
- Dependencies (PyTorch, etc.) (~250-400 MB)

**Expected time:** 10-20 minutes on a decent connection.

**Check installation:**
```bash
python3 -c "import cv2; print('OpenCV:', cv2.__version__)"
python3 -c "import ultralytics; print('Ultralytics:', ultralytics.__version__)"
```

You should see version numbers printed.

---

## Model Download and Verification

### Understanding YOLOv8 Model Download

**YOLOv8n model weights are NOT included in the repository** (they're in `.gitignore`). The first time you run inference, Ultralytics will **automatically download** the model from the internet.

### Option A: Auto-Download on First Use (Recommended)

The simplest approach — the model downloads automatically when you first run detection:

```bash
cd ~/ecosense-ai
source .venv/bin/activate

# This will trigger model download
python3 scripts/demo_batch.py --image tests/sample_image.jpg
```

**What happens:**
1. Ultralytics detects that `yolov8n.pt` doesn't exist
2. Downloads from GitHub releases (~6 MB)
3. Caches it in `~/.config/Ultralytics/`
4. Runs inference

**Expected output:**
```
Downloading https://github.com/ultralytics/assets/releases/download/v8.2.0/yolov8n.pt to /home/pi/.config/Ultralytics/yolov8n.pt...
100%|██████████| 6.23M/6.23M [00:03<00:00, 2.00MB/s]
```

### Option B: Pre-Download Model (Offline Deployment)

If the Raspberry Pi **won't have internet access** during deployment, pre-download the model:

**On your Windows computer** (with internet):

1. Download YOLOv8n weights:
   ```powershell
   # Download from Ultralytics releases
   Invoke-WebRequest -Uri "https://github.com/ultralytics/assets/releases/download/v8.2.0/yolov8n.pt" -OutFile "yolov8n.pt"
   ```

2. Transfer to Raspberry Pi:
   ```powershell
   scp yolov8n.pt pi@ecosense-pi.local:~/ecosense-ai/
   ```

**On the Raspberry Pi:**

3. Place the model in the cache directory:
   ```bash
   mkdir -p ~/.config/Ultralytics
   mv ~/ecosense-ai/yolov8n.pt ~/.config/Ultralytics/
   ```

Now inference will work without internet.

### Verify Model Installation

```bash
cd ~/ecosense-ai
source .venv/bin/activate

python3 -c "
from ultralytics import YOLO
model = YOLO('yolov8n.pt')
print('Model loaded successfully')
print('Model classes:', len(model.names))
"
```

**Expected output:**
```
Model loaded successfully
Model classes: 80
```

---

## Camera Setup and Testing

### Option A: Raspberry Pi Camera Module

**1. Enable Camera Interface:**

```bash
sudo raspi-config
```

Navigate to:
- **3 Interface Options** → **I1 Legacy Camera** → **No** (use libcamera)
- **Finish** and reboot

**2. Test Camera with libcamera:**

```bash
# Take a test photo
libcamera-still -o test.jpg

# View it (if you have a display connected)
display test.jpg
```

**3. Test with OpenCV:**

```bash
cd ~/ecosense-ai
source .venv/bin/activate

python3 << 'EOF'
import cv2
import numpy as np

# For Pi Camera Module, use libcamera via subprocess
import subprocess
import os

# Capture via libcamera
subprocess.run(['libcamera-still', '-o', 'capture.jpg', '-t', '1', '--width', '640', '--height', '480'])

# Read with OpenCV
img = cv2.imread('capture.jpg')
print(f"Captured image: {img.shape}")
os.remove('capture.jpg')
EOF
```

**Expected output:**
```
Captured image: (480, 640, 3)
```

### Option B: USB Webcam

**1. Connect USB webcam to Raspberry Pi**

**2. Find camera device:**

```bash
ls /dev/video*
```

You should see `/dev/video0` (or `/dev/video1`, etc.)

**3. Test with OpenCV:**

```bash
cd ~/ecosense-ai
source .venv/bin/activate

python3 << 'EOF'
import cv2

cap = cv2.VideoCapture(0)  # 0 for /dev/video0
ret, frame = cap.read()
cap.release()

if ret:
    print(f"Camera working! Frame shape: {frame.shape}")
else:
    print("Failed to capture frame")
EOF
```

**Expected output:**
```
Camera working! Frame shape: (480, 640, 3)
```

---

## Running Your First Detection

### Test 1: Create a Sample Image

**Take a photo of waste items** (bottle, banana, fork, etc.):

**Using libcamera (Pi Camera Module):**
```bash
libcamera-still -o chamber_test.jpg --width 640 --height 480
```

**Using USB webcam:**
```bash
fswebcam -r 640x480 chamber_test.jpg
```

Or transfer a test image from your computer:
```powershell
# From Windows
scp test_image.jpg pi@ecosense-pi.local:~/ecosense-ai/
```

### Test 2: Run Single-Image Detection

```bash
cd ~/ecosense-ai
source .venv/bin/activate

python3 scripts/demo_batch.py --image chamber_test.jpg
```

**Expected output:**
```json
{
  "batch_id": "chamber_test",
  "status": "SORT",
  "destination": "plastic",
  "detections": [
    {
      "label": "bottle",
      "category": "plastic",
      "confidence": 0.88,
      "bbox": [120.5, 85.0, 310.2, 420.8]
    }
  ],
  "reason": "All routable detection(s) map to 'plastic'",
  "inference_ms": 456.2
}
```

**Note the `inference_ms` value** — this is the actual inference time on your Raspberry Pi 5.

### Test 3: Run Tests

```bash
cd ~/ecosense-ai
source .venv/bin/activate

pytest
```

**Expected output:**
```
======================== 68 passed in X.XXs ========================
```

If you see **66 passed, 2 skipped**, it means OpenCV didn't install correctly. The 2 skipped tests require `cv2`.

---

## Performance Benchmarking

### Benchmark 1: Inference Speed

Create a benchmark script:

```bash
cd ~/ecosense-ai
nano benchmark_inference.py
```

Paste this:

```python
#!/usr/bin/env python3
"""Benchmark YOLOv8n inference speed on Raspberry Pi 5."""

import time
import numpy as np
from ecosense_ai.detection.detector import WasteDetector, DetectorConfig

# Create a dummy 640×480 image
image = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)

# Initialize detector
print("Loading model...")
detector = WasteDetector(DetectorConfig(model_path="yolov8n.pt", device="cpu"))
detector.load()
print("Model loaded.\n")

# Warmup (first inference is slower)
print("Warmup inference...")
detector.detect(image)

# Benchmark
num_runs = 10
times = []

print(f"\nRunning {num_runs} inferences...")
for i in range(num_runs):
    t0 = time.perf_counter()
    detections, _ = detector.detect(image)
    elapsed_ms = (time.perf_counter() - t0) * 1000
    times.append(elapsed_ms)
    print(f"  Run {i+1}: {elapsed_ms:.1f} ms")

# Statistics
mean_ms = np.mean(times)
min_ms = np.min(times)
max_ms = np.max(times)
std_ms = np.std(times)

print("\n" + "=" * 50)
print("BENCHMARK RESULTS")
print("=" * 50)
print(f"Mean inference time : {mean_ms:.1f} ms")
print(f"Min inference time  : {min_ms:.1f} ms")
print(f"Max inference time  : {max_ms:.1f} ms")
print(f"Std deviation       : {std_ms:.1f} ms")
print(f"\nFrames per second   : {1000/mean_ms:.2f} FPS")
print("=" * 50)
```

Save and run:

```bash
python3 benchmark_inference.py
```

**Expected output (Raspberry Pi 5, CPU):**
```
==================================================
BENCHMARK RESULTS
==================================================
Mean inference time : 420.3 ms
Min inference time  : 398.2 ms
Max inference time  : 465.7 ms
Std deviation       : 18.4 ms

Frames per second   : 2.38 FPS
==================================================
```

**Acceptable range:** 300-600 ms per image on Raspberry Pi 5 (CPU inference).

### Benchmark 2: Memory Usage

```bash
# While the benchmark is running, check memory in another terminal
ssh pi@ecosense-pi.local
htop
```

Look for the Python process — it should use **<2 GB RAM**.

### Benchmark 3: Temperature

```bash
# Check CPU temperature
vcgencmd measure_temp
```

**Safe operating temperature:** <70°C  
**Add cooling if:** >75°C during sustained inference

---

## Camera Integration Script

Create a full camera-to-decision script:

```bash
cd ~/ecosense-ai
nano capture_and_sort.py
```

Paste this:

```python
#!/usr/bin/env python3
"""
Capture an image from the camera and run detection + decision.
Supports both Pi Camera Module and USB webcam.
"""

import sys
import subprocess
import os
from pathlib import Path

from ecosense_ai.detection.detector import WasteDetector
from ecosense_ai.detection.preprocessor import ImagePreprocessor
from ecosense_ai.decision import BatchDecisionEngine

def capture_picamera(output_path: str):
    """Capture using Raspberry Pi Camera Module via libcamera."""
    subprocess.run([
        'libcamera-still',
        '-o', output_path,
        '--width', '640',
        '--height', '480',
        '-t', '1',  # 1ms timeout (immediate capture)
        '--nopreview'
    ], check=True)

def capture_usb_webcam(output_path: str, device: int = 0):
    """Capture using USB webcam via OpenCV."""
    import cv2
    cap = cv2.VideoCapture(device)
    ret, frame = cap.read()
    cap.release()
    
    if not ret:
        raise RuntimeError(f"Failed to capture from /dev/video{device}")
    
    cv2.imwrite(output_path, frame)

def main():
    camera_type = sys.argv[1] if len(sys.argv) > 1 else "picam"
    
    print("=" * 60)
    print("EcoSense AI — Chamber Detection")
    print("=" * 60)
    
    # Capture image
    temp_image = "/tmp/chamber_capture.jpg"
    
    try:
        if camera_type == "picam":
            print("\n[1/4] Capturing from Pi Camera Module...")
            capture_picamera(temp_image)
        elif camera_type == "usb":
            print("\n[1/4] Capturing from USB webcam...")
            capture_usb_webcam(temp_image, device=0)
        else:
            print(f"Unknown camera type: {camera_type}")
            print("Usage: python3 capture_and_sort.py [picam|usb]")
            sys.exit(1)
        
        print(f"      Saved to: {temp_image}")
        
        # Initialize components
        print("\n[2/4] Loading AI model...")
        preprocessor = ImagePreprocessor()
        detector = WasteDetector()
        engine = BatchDecisionEngine()
        
        # Process image
        print("\n[3/4] Running detection...")
        image = preprocessor.load_from_file(temp_image)
        detections, inference_ms = detector.detect(image)
        
        print(f"      Detected {len(detections)} object(s)")
        print(f"      Inference time: {inference_ms:.1f} ms")
        
        # Make decision
        print("\n[4/4] Making sorting decision...")
        result = engine.decide(detections, inference_ms=inference_ms)
        
        # Print result
        print("\n" + "=" * 60)
        print("SORTING DECISION")
        print("=" * 60)
        print(f"Status      : {result.status.value}")
        print(f"Destination : {result.destination.value if result.destination else 'N/A'}")
        print(f"Reason      : {result.reason}")
        print(f"Detections  : {len(result.detections)}")
        
        if result.detections:
            print("\nDetected Objects:")
            for i, det in enumerate(result.detections, 1):
                print(f"  {i}. {det.label} → {det.category.value} (confidence: {det.confidence:.2f})")
        
        print("=" * 60)
        
        # Cleanup
        os.remove(temp_image)
        
    except Exception as exc:
        print(f"\nERROR: {exc}")
        sys.exit(1)

if __name__ == "__main__":
    main()
```

Save and make it executable:

```bash
chmod +x capture_and_sort.py
```

**Run it:**

```bash
# For Pi Camera Module
python3 capture_and_sort.py picam

# For USB webcam
python3 capture_and_sort.py usb
```

---

## Troubleshooting

### Issue 1: "ModuleNotFoundError: No module named 'ultralytics'"

**Cause:** Vision dependencies not installed or venv not activated.

**Fix:**
```bash
cd ~/ecosense-ai
source .venv/bin/activate
pip install opencv-python-headless ultralytics
```

### Issue 2: Inference is Very Slow (>1000 ms)

**Causes:**
- Thermal throttling (CPU too hot)
- Running other heavy processes
- Using a model larger than yolov8n

**Fixes:**
1. Check temperature:
   ```bash
   vcgencmd measure_temp
   ```
   Add cooling if >75°C

2. Close other programs:
   ```bash
   htop  # Press F9 to kill heavy processes
   ```

3. Verify you're using yolov8n (not yolov8s, m, l, x):
   ```bash
   ls ~/.config/Ultralytics/
   ```

### Issue 3: Camera Not Detected

**Pi Camera Module:**
```bash
# Enable camera
sudo raspi-config
# Navigate to Interface Options → Legacy Camera → No

# Reboot
sudo reboot

# Test
libcamera-hello
```

**USB Webcam:**
```bash
# Check if detected
ls /dev/video*

# Check permissions
sudo usermod -a -G video $USER
# Logout and login again
```

### Issue 4: Out of Memory

**Symptoms:** Inference crashes or system freezes.

**Fixes:**
1. Close other programs
2. Use 16 GB RAM model of Raspberry Pi 5
3. Reduce image size:
   ```python
   DetectorConfig(imgsz=416)  # Instead of 640
   ```

### Issue 5: "libcamera-still: command not found"

**Fix:**
```bash
sudo apt update
sudo apt install libcamera-apps -y
```

---

## Next Steps

Once everything is working on the Raspberry Pi:

1. **Test with real waste items** (bottles, food, cutlery)
2. **Measure actual accuracy** (compare predictions with known items)
3. **Document edge cases** (overlapping objects, poor lighting)
4. **Integrate with sorting controller** (Phase 6)
5. **Consider fine-tuning** if accuracy is insufficient (Phase 7)

---

## Quick Reference Commands

```bash
# Activate venv
cd ~/ecosense-ai && source .venv/bin/activate

# Run single detection
python3 scripts/demo_batch.py --image test.jpg

# Capture and sort (Pi Camera)
python3 capture_and_sort.py picam

# Capture and sort (USB webcam)
python3 capture_and_sort.py usb

# Run tests
pytest

# Check temperature
vcgencmd measure_temp

# Check memory usage
free -h
```

---

## Summary

You now know how to:
- ✅ Set up Raspberry Pi OS
- ✅ Transfer the project to the Pi
- ✅ Install all dependencies
- ✅ Download YOLOv8n model weights
- ✅ Set up and test the camera
- ✅ Run your first detection
- ✅ Benchmark inference speed
- ✅ Troubleshoot common issues

**Your Raspberry Pi 5 is now ready to run EcoSense AI!**
