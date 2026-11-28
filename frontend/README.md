# EyeFac Safety Analytics

Create a modern, industrial dark-mode web dashboard called "EyeFac" with the subtitle "Industrial Computer Vision & Safety Analytics".

Design & Layout:

- Use a sleek dark slate/charcoal theme (#0f172a background, #1e293b cards) with industrial safety amber (#f59e0b) and emerald/red status accents.

- Top Header: Logo icon (eye/camera) + "EyeFac" title, a live system status badge ("API Connected" / "Ready"), and a clean info indicator.

- Left Sidebar (Module Selector): Allow the user to switch between 3 computer vision modules using module_id ("proximity", "obstacle", "counter"):

  1. "Forklift & Pedestrian Proximity" (Badge: YOLOv11 + Geometry)

  2. "Emergency Exit Obstacle Check" (Badge: Classic OpenCV)

  3. "Production Line Counter & Jam Alert" (Badge: ByteTrack + Debounce)

- Main Center Area (Video Stream & Controls):

  - Three input source tabs: "Sample Factory Video", "Upload Video File", and "Live Webcam".

  - A large 16:9 video display container rendering an MJPEG stream via <img> tag from http://localhost:8000/video_feed/{module_id}?source={source_type} when running, with a clean placeholder state when stopped.

  - Control buttons below the video: "Start Analysis" (amber/green), "Stop" (red), and "Reset Baseline / Counter" (POST to http://localhost:8000/reset/{module_id}).

- Right Panel (Live Telemetry & Engineering Logic):

  - Real-time KPI cards polling GET http://localhost:8000/status every 1 second: Status (SAFE / ALERT), Active Count / Distance Metric, and FPS.

  - Recent Alert Log list with timestamps.

  - A collapsible "Why This Method?" info card explaining the CV technique used for the active module so it looks like a complete engineering demo.

Keep the UI clean, responsive, and ready to connect to a Python FastAPI backend running on localhost:8000 with zero complex dependencies.

This project was built with [Lovable](https://lovable.dev).

## Build with Lovable

Continue developing this project in the [Lovable editor](https://lovable.dev/projects/65950633-2c6d-4422-b168-fe520104d4c5).

- **Ship faster**: describe what you want to build and Lovable handles the code.
- **Stay in sync**: every change made in Lovable is committed straight to this repository.
- **Full ownership**: this code is yours. Push to `main` on GitHub and your changes sync back into Lovable, ready for your next prompt.

## Development

Prefer working locally? You need Node.js and npm — [install with nvm](https://github.com/nvm-sh/nvm#installing-and-updating).

```sh
git clone <this-repository-url>
cd <repository-name>
npm i
npm run dev
```
