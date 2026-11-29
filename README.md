# EyeFac: Industrial Computer Vision & Safety Analytics Platform

This project is a complete, end-to-end **Industrial Computer Vision & Safety Analytics Platform** designed for real-time warehouse safety, automated conveyor parcel inspection, and facility occupancy monitoring. Instead of applying a single heavy neural network to every scenario, EyeFac pairs the optimal vision architecture with each operational task—combining **Custom YOLO + ByteTrack**, **Perspective Homography + HSV Inspection**, and **Classical OpenCV Edge/Hysteresis Filtering** behind a unified **FastAPI** backend and **React** dashboard.

---

## 🎬 System Demos

### 01. Forklift & Worker Proximity (`Custom YOLO + ByteTrack`)
![Forklift & Worker Proximity Demo](assets/proximity_demo.gif)

### 02. Conveyor Parcel Sorting & Inspection (`OpenCV + Homography + Centroid`)
![Conveyor Parcel Sorting Demo](assets/sorting_demo.gif)

### 03. Smart Parking Occupancy Monitor (`Classic OpenCV + ROI`)
![Smart Parking Occupancy Demo](assets/parking_demo.gif)

---

## Vision Modules & Technical Capabilities

The platform is divided into three specialized industrial analytics modules, selectable directly from the live control center:

1. **Forklift & Worker Proximity (`Custom YOLO + ByteTrack`)**
   * Fuses a custom fine-tuned forklift detection model with `YOLOv11n` + **ByteTrack** to maintain persistent Worker IDs across frames.
   * Eliminates operator false alarms using cabin bounding-box containment ratios and ground-elevation geometry.
   * Computes real-time ground-plane Euclidean distance per pedestrian and triggers individual breach alerts.
2. **Conveyor Parcel Sorting & Inspection (`OpenCV + Homography + Centroid`)**
   * Applies a four-point perspective homography transform (`warpPerspective`) to rectify the angled conveyor belt into a flat top-down plane (`500x260`).
   * Detects shipping labels using HSV-based brightness and saturation thresholds, evaluates visible label area, and classifies packaging types based on color distribution.
   * Tracks parcels via directional centroid matching (`right-to-left` motion filter) and assigns sequential IDs (`PKG-01`, `PKG-02`...) upon crossing the virtual count line.
3. **Smart Parking Occupancy Monitor (`Classic OpenCV + ROI`)**
   * Maps **246 facility parking slots** via inner-padded ROI coordinates to prevent adjacent vehicle edges or camera jitter from bleeding into neighboring spaces.
   * Extracts Canny edge density on Gaussian-smoothed grayscale frames to distinguish smooth asphalt from vehicle contours on pure CPU.
   * Applies asymmetric dual-threshold hysteresis (`3.2%` occupy / `2.0%` free) and a 15-frame temporal buffer to eliminate pedestrian false positives and dark-vehicle flicker.

---

## Tech Stack

| Category | Technologies |
| :--- | :--- |
| **Deep Learning & Tracking** | **Ultralytics YOLOv11n**, Custom Fine-Tuned Weights, **ByteTrack** |
| **Classical Computer Vision** | **OpenCV** (Perspective Homography, HSV Segmentation, Morphological Ops, Canny Edge) |
| **Backend API & Streaming** | **FastAPI**, Uvicorn, Real-Time MJPEG Video Streaming & Telemetry Endpoints |
| **Frontend UI** | **React 18**, TypeScript, Vite, Tailwind CSS *(Prototyped with Lovable & engineered for live telemetry)* |

---

## System Architecture & Workflow

The solution is structured into four integrated stages connecting computer vision inference with operator telemetry:

### 1. Multi-Paradigm Vision Pipeline
Each module runs an isolated, stateful processing engine (`proximity.py`, `sorting.py`, `counter.py`) optimized for its specific camera geometry—balancing GPU/CPU neural inference for complex safety zones lightweight CPU-based classical OpenCV pipelines for fixed-geometry inspection.

### 2. Spatial Calibration & False-Positive Suppression
- **Cabin Geometry Filtering:** Separates seated forklift drivers from nearby floor personnel in 2D camera space.
- **Bird's-Eye Homography:** Removes perspective distortion on angled conveyor lines before segmentation and counting.
- **Temporal Hysteresis:** Stabilizes slot occupancy states across consecutive frames to prevent flickering alerts.

### 3. Real-Time Streaming & Telemetry Sync
- The **FastAPI** backend processes incoming video feeds (built-in industrial sample streams or custom user uploads) and serves annotated frames via MJPEG streaming alongside live JSON status metrics (`SAFE` / `ALERT`, FPS, active counts, and breach logs).

### 4. Interactive Operator Dashboard
- Built with **React + TypeScript** (initial UI layout prototyped via **Lovable** and refined for live telemetry), providing instant module switching, real-time alert logs, and architectural documentation cards.

---
## Key Engineering Decisions

EyeFac follows a task-specific computer vision strategy rather than relying on a single detection architecture across all scenarios.

- **Model Selection:** Deep learning-based detection and tracking are applied to complex dynamic safety scenarios where object recognition and persistent identities are essential.
- **Geometric Calibration:** Perspective homography is used to normalize conveyor geometry, enabling more consistent parcel tracking and virtual line-crossing analysis.
- **Computational Efficiency:** Classical image processing techniques are preferred for fixed-camera environments such as parking occupancy monitoring, reducing dependency on computationally expensive neural inference.
- **Modular Architecture:** Each vision module operates with an independent processing pipeline while sharing a unified API and monitoring interface.

- ---
## Installation & Usage

You can run both the FastAPI inference server and the React dashboard locally.

### Prerequisites
- **Python 3.10+**
- **Node.js 18+ & npm**

### Quick Start

1. **Clone the Repository**
   ```bash
   git clone https://github.com/itselif/EyeFac-Industrial-Computer-Vision.git
   ```

2. **Start the Backend (FastAPI)**
   ```bash
   cd backend
   python -m venv venv
   # Windows:
   venv\Scripts\activate
   # Linux/macOS:
   source venv/bin/activate

   pip install -r requirements.txt
   uvicorn main:app --reload --host 0.0.0.0 --port 8000
   ```

3. **Start the Frontend (React + Vite)**
   Open a second terminal in the project root directory:
   ```bash
   npm install
   npm run dev
   ```

4. **Access the Dashboard**
   Open your browser and navigate to `http://localhost:5173`, verify the top-right badge reads **`API Connected`**, and select any vision module to start live analysis.

---

## License

This project is open-source and available under the **MIT License**.<img width="400" height="225" alt="proximity_demo" src="https://github.com/user-attachments/assets/a8134fa1-f45a-41eb-87cc-200bf09f134a" />
