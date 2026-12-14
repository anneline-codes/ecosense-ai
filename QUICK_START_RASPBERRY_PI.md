# EcoSense AI — Raspberry Pi Quick Start

**One-page reference for deploying to Raspberry Pi 5**

---

## 📋 Prerequisites Checklist

- [ ] Raspberry Pi 5 (8 GB or 16 GB RAM)
- [ ] microSD card (32 GB+) with Raspberry Pi OS (64-bit)
- [ ] Camera (Pi Camera Module 3 OR USB webcam)
- [ ] Internet connection (for initial setup)
- [ ] This project (`ecosense-ai` folder)

---

## 🚀 5-Minute Setup

### 1️⃣ Transfer Project to Pi

**Option A — SCP from Windows:**
```powershell
cd "C:\Users\Anne Line\Documents\akazi\COPED\AI\ecosense-ai"
scp -r . pi@ecosense-pi.local:~/ecosense-ai
```

**Option B — USB drive:**
- Copy folder to USB → Insert into Pi → Copy to `/home/pi/ecosense-ai`

**Option C — Git clone:**
```bash
ssh pi@ecosense-pi.local
git clone YOUR_REPO_URL ~/ecosense-ai
```

---

### 2️⃣ Install Dependencies (on Raspberry Pi)

```bash
# SSH into Pi
ssh pi@ecosense-pi.local

# Navigate to project
cd ~/ecosense-ai

# Create venv
python3 -m venv .venv
source .venv/bin/activate

# Install
pip install --upgrade pip
pip install -e .
pip install opencv-python-headless ultralytics
```

**Time:** 10-15 minutes (downloads ~400 MB)

---

### 3️⃣ Verify Installation

```bash
# Should show 68 passed
pytest

# Should print versions
python3 -c "import cv2; print('OpenCV:', cv2.__version__)"
python3 -c "import ultralytics; print('Ultralytics:', ultralytics.__version__)"
```

---

### 4️⃣ Test Camera

**Pi Camera Module:**
```bash
libcamera-still -o test.jpg
```

**USB Webcam:**
```bash
python3 -c "
import cv2
cap = cv2.VideoCapture(0)
ret, frame = cap.read()
cap.release()
print('Camera OK!' if ret else 'Camera FAILED')
"
```

---

### 5️⃣ Run First Detection

```bash
# Capture an image
libcamera-still -o waste_test.jpg --width 640 --height 480

# Run detection
python3 scripts/demo_batch.py --image waste_test.jpg
```

**Expected:** JSON output with status (SORT/HOLD), destination, detections, and inference time.

---

## 📸 Camera Integration Script

**Create `capture_and_sort.sh`:**

```bash
#!/bin/bash
cd ~/ecosense-ai
source .venv/bin/activate

# Capture image
libcamera-still -o /tmp/chamber.jpg --width 640 --height 480 --nopreview -t 1

# Run detection
python3 scripts/demo_batch.py --image /tmp/chamber.jpg

# Cleanup
rm /tmp/chamber.jpg
```

**Make executable:**
```bash
chmod +x capture_and_sort.sh
```

**Run:**
```bash
./capture_and_sort.sh
```

---

## ⚡ Performance Benchmarks

| Metric | Expected Value (RPi5 CPU) |
|---|---|
| **Inference time** | 300-600 ms per 640×640 image |
| **Memory usage** | <2 GB |
| **Temperature** | <70°C (add cooling if >75°C) |
| **FPS** | ~2-3 frames/second |

**Check temp:**
```bash
vcgencmd measure_temp
```

**Check memory:**
```bash
free -h
```

---

## 🔧 Troubleshooting

| Problem | Quick Fix |
|---|---|
| `ModuleNotFoundError: ultralytics` | `source .venv/bin/activate` then `pip install ultralytics` |
| Inference >1000 ms | Check temp (`vcgencmd measure_temp`), add cooling, close other programs |
| Camera not found | `sudo raspi-config` → Interface → Enable camera, reboot |
| Out of memory | Close other programs, use 16 GB Pi, or reduce `imgsz=416` |
| Tests fail (2 skipped OK, >2 = issue) | Reinstall: `pip install opencv-python-headless` |

---

## 📁 Important Files on Pi

| Path | Purpose |
|---|---|
| `~/ecosense-ai/` | Project root |
| `~/ecosense-ai/.venv/` | Virtual environment |
| `~/.config/Ultralytics/yolov8n.pt` | Model weights (~6 MB, auto-downloaded) |
| `/tmp/chamber.jpg` | Temporary capture location |

---

## 🎯 Daily Use Commands

```bash
# Activate environment
cd ~/ecosense-ai && source .venv/bin/activate

# Single detection
python3 scripts/demo_batch.py --image test.jpg

# Batch evaluation
python3 scripts/run_evaluation.py --images data/test_images

# Run tests
pytest

# Temperature check
vcgencmd measure_temp
```

---

## 🔄 Auto-Start on Boot (Optional)

**Create systemd service:**

```bash
sudo nano /etc/systemd/system/ecosense.service
```

**Paste:**

```ini
[Unit]
Description=EcoSense AI Waste Sorting
After=network.target

[Service]
Type=simple
User=pi
WorkingDirectory=/home/pi/ecosense-ai
ExecStart=/home/pi/ecosense-ai/.venv/bin/python3 /home/pi/ecosense-ai/your_main_script.py
Restart=always

[Install]
WantedBy=multi-user.target
```

**Enable:**
```bash
sudo systemctl enable ecosense.service
sudo systemctl start ecosense.service
```

---

## 📞 Support

**Full documentation:**
- `README.md` — Overview and architecture
- `RASPBERRY_PI_DEPLOYMENT.md` — Detailed deployment guide
- `USAGE_GUIDE.md` — API and configuration
- `PROJECT_SUMMARY.md` — Complete project info

**Test everything works:**
```bash
cd ~/ecosense-ai
source .venv/bin/activate
pytest
```

**Expected:** `68 passed` ✅

---

## ✅ Deployment Checklist

- [ ] Project transferred to Pi
- [ ] Virtual environment created
- [ ] Dependencies installed (`opencv-python-headless`, `ultralytics`)
- [ ] All tests pass (`pytest`)
- [ ] Camera working (libcamera or USB)
- [ ] YOLOv8n model downloaded (auto on first run)
- [ ] First detection successful
- [ ] Inference time measured (300-600 ms OK)
- [ ] Temperature acceptable (<70°C)

**Once all checked, your Pi is production-ready!** 🎉
