import cv2
import time
import os
from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from modules.parking import ParkingLotMonitor

app = FastAPI(title="EyeFac Computer Vision API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

parking_monitor = ParkingLotMonitor()

system_state = {
    "status": "SAFE",
    "metric": 0,
    "fps": 0.0,
    "alerts": []
}

os.makedirs("uploads", exist_ok=True)
uploaded_video_path = None

@app.post("/upload")
async def upload_video(file: UploadFile = File(...)):
    global uploaded_video_path
    file_path = os.path.join("uploads", file.filename)
    with open(file_path, "wb") as f:
        f.write(await file.read())
    uploaded_video_path = file_path
    return {"filename": file.filename}

@app.post("/reset/{module_id}")
def reset_module(module_id: str):
    system_state["status"] = "SAFE"
    return {"status": "reset_ok"}

@app.get("/status")
def get_status():
    return system_state

def generate_frames(module_id: str, source: str):
    if source == "webcam":
        cap = cv2.VideoCapture(0)
    elif source == "upload" and uploaded_video_path:
        cap = cv2.VideoCapture(uploaded_video_path)
    else:
        cap = cv2.VideoCapture("sample_videos/parking_demo.mp4")

    prev_time = time.time()

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            continue

        processed_frame, status, metric = parking_monitor.process_frame(frame)

        curr_time = time.time()
        fps = round(1 / max(curr_time - prev_time, 0.001), 1)
        prev_time = curr_time

        system_state["status"] = status
        system_state["metric"] = metric
        system_state["fps"] = fps

        _, buffer = cv2.imencode('.jpg', processed_frame)
        frame_bytes = buffer.tobytes()

        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')

    cap.release()

@app.get("/video_feed/{module_id}")
def video_feed(module_id: str, source: str = "sample"):
    return StreamingResponse(
        generate_frames(module_id, source),
        media_type="multipart/x-mixed-replace; boundary=frame"
    )