import cv2
import time
import os
import traceback
from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from modules.parking import ParkingLotMonitor
from modules.proximity import ProximityMonitor
from modules.sorting import ConveyorSortingMonitor

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SAMPLE_DIR = os.path.join(BASE_DIR, "sample_videos")
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

app = FastAPI(title="EyeFac Computer Vision API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

parking_monitor = ParkingLotMonitor()
proximity_monitor = ProximityMonitor()
sorting_monitor = ConveyorSortingMonitor()

system_state = {
    "status": "SAFE",
    "metric": "0 pcs",
    "count": 0,
    "fps": 0.0,
    "alerts": [],
    "active_module": "parking"
}

uploaded_video_path = None
active_stream_id = 0


@app.post("/upload")
async def upload_video(file: UploadFile = File(...)):
    global uploaded_video_path
    file_path = os.path.join(UPLOAD_DIR, file.filename)
    with open(file_path, "wb") as f:
        f.write(await file.read())
    uploaded_video_path = file_path
    return {"filename": file.filename}


@app.post("/reset/{module_id}")
def reset_module(module_id: str):
    if module_id == "sorting":
        sorting_monitor.reset()
        system_state["count"] = 0
        system_state["metric"] = "0 pcs"
    else:
        system_state["count"] = None
        system_state["metric"] = None
    system_state["status"] = "SAFE"
    return {"status": "reset_ok"}


@app.get("/status")
def get_status():
    if system_state.get("active_module") == "sorting":
        c = int(sorting_monitor.total_counted)
        system_state["count"] = c
        system_state["metric"] = f"{c} pcs"
    return system_state


def generate_frames(module_id: str, source: str):
    global active_stream_id
    active_stream_id += 1
    my_stream_id = active_stream_id

    system_state["active_module"] = module_id

    if module_id == "sorting":
        sorting_monitor.reset()
        system_state["count"] = 0
        system_state["metric"] = "0 pcs"

    if source == "upload" and uploaded_video_path and os.path.exists(uploaded_video_path):
        video_path = uploaded_video_path
    else:
        if module_id == "proximity":
            video_path = os.path.join(SAMPLE_DIR, "forklift_demo.mp4")
        elif module_id == "sorting":
            video_path = os.path.join(SAMPLE_DIR, "conveyor.mp4")
        else:
            video_path = os.path.join(SAMPLE_DIR, "parking_demo.mp4")

    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print(f"[HATA] Video acilamadi: {video_path}")
        return

    prev_time = time.time()

    try:
        while cap.isOpened() and my_stream_id == active_stream_id:
            ret, frame = cap.read()
            if not ret:
                if module_id == "sorting":
                    sorting_monitor.reset()
                    system_state["count"] = 0
                    system_state["metric"] = "0 pcs"
                cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                continue

            if module_id == "proximity":
                processed_frame, status, metric = proximity_monitor.process_frame(frame)
                system_state["count"] = None
                system_state["metric"] = metric
            elif module_id == "sorting":
                processed_frame, status, metric = sorting_monitor.process_frame(frame)
                system_state["count"] = int(sorting_monitor.total_counted)
                system_state["metric"] = metric
            else:
                processed_frame, status, metric = parking_monitor.process_frame(frame)
                system_state["count"] = metric
                system_state["metric"] = metric

            curr_time = time.time()
            fps = round(1 / max(curr_time - prev_time, 0.001), 1)
            prev_time = curr_time

            system_state["status"] = status
            system_state["fps"] = fps

            ok, buffer = cv2.imencode('.jpg', processed_frame)
            if not ok:
                continue

            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')

            time.sleep(0.03)
    except Exception:
        print("[HATA] Kare isleme sirasinda istisna:")
        traceback.print_exc()
    finally:
        cap.release()


@app.get("/video_feed/{module_id}")
def video_feed(module_id: str, source: str = "sample"):
    return StreamingResponse(
        generate_frames(module_id, source),
        media_type="multipart/x-mixed-replace; boundary=frame"
    )