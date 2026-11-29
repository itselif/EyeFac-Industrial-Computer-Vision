import cv2
import os
import math
import numpy as np
from ultralytics import YOLO

class ProximityMonitor:
    def __init__(self):
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        forklift_weights = os.path.join(base_dir, "best.pt")

        self.forklift_model = YOLO(forklift_weights)
        self.person_model = YOLO("yolo11n.pt")

        self.danger_distance_m = 2.5
        self.pixels_per_meter = 70.0

    def _fit_to_canvas(self, frame, target_w=960, target_h=540):
        h, w = frame.shape[:2]
        scale = min(target_w / w, target_h / h)
        new_w, new_h = int(w * scale), int(h * scale)
        resized = cv2.resize(frame, (new_w, new_h))
        canvas = np.zeros((target_h, target_w, 3), dtype=np.uint8)
        x_offset = (target_w - new_w) // 2
        y_offset = (target_h - new_h) // 2
        canvas[y_offset:y_offset + new_h, x_offset:x_offset + new_w] = resized
        return canvas

    def _is_operator_inside(self, p_box, f_box):
        px1, py1, px2, py2 = p_box
        fx1, fy1, fx2, fy2 = f_box

        if py2 >= fy2 - 12:
            return False

        ix1, iy1 = max(px1, fx1), max(py1, fy1)
        ix2, iy2 = min(px2, fx2), min(py2, fy2)
        if ix2 <= ix1 or iy2 <= iy1:
            return False

        inter_area = (ix2 - ix1) * (iy2 - iy1)
        person_area = max((px2 - px1) * (py2 - py1), 1)
        return (inter_area / person_area) >= 0.70

    def _draw_modern_box(self, frame, x1, y1, x2, y2, color, label):
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 1)
        c_len = min(14, (x2 - x1) // 3, (y2 - y1) // 3)
        t = 2
        cv2.line(frame, (x1, y1), (x1 + c_len, y1), color, t)
        cv2.line(frame, (x1, y1), (x1, y1 + c_len), color, t)
        cv2.line(frame, (x2, y1), (x2 - c_len, y1), color, t)
        cv2.line(frame, (x2, y1), (x2, y1 + c_len), color, t)
        cv2.line(frame, (x1, y2), (x1 + c_len, y2), color, t)
        cv2.line(frame, (x1, y2), (x1, y2 - c_len), color, t)
        cv2.line(frame, (x2, y2), (x2 - c_len, y2), color, t)
        cv2.line(frame, (x2, y2), (x2, y2 - c_len), color, t)

        (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_DUPLEX, 0.43, 1)
        ly1 = max(y1 - th - 8, 2)
        cv2.rectangle(frame, (x1, ly1), (x1 + tw + 10, ly1 + th + 6), (15, 23, 42), -1)
        cv2.rectangle(frame, (x1, ly1), (x1 + 3, ly1 + th + 6), color, -1)
        cv2.putText(frame, label, (x1 + 6, ly1 + th + 2),
                    cv2.FONT_HERSHEY_DUPLEX, 0.43, (248, 250, 252), 1, cv2.LINE_AA)

    def process_frame(self, frame):
        frame = self._fit_to_canvas(frame, 960, 540)

        f_results = self.forklift_model.predict(frame, imgsz=960, conf=0.22, verbose=False)
        forklifts = []
        for r in f_results:
            for box in r.boxes:
                cls_name = self.forklift_model.names[int(box.cls[0])].lower()
                if "forklift" in cls_name or len(self.forklift_model.names) == 1:
                    x1, y1, x2, y2 = map(int, box.xyxy[0])
                    foot = (int((x1 + x2) / 2), y2)
                    forklifts.append((x1, y1, x2, y2, foot))

        p_results = self.person_model.track(
            frame, imgsz=960, classes=[0], conf=0.22, persist=True, tracker="bytetrack.yaml", verbose=False
        )
        persons = []
        for idx, r in enumerate(p_results):
            for box in r.boxes:
                x1, y1, x2, y2 = map(int, box.xyxy[0])
                track_id = int(box.id[0]) if box.id is not None else (idx + 1)
                foot = (int((x1 + x2) / 2), y2)
                persons.append((track_id, x1, y1, x2, y2, foot))

        min_distance = None
        is_alert = False
        alert_details = []

        for (fx1, fy1, fx2, fy2, f_foot) in forklifts:
            self._draw_modern_box(frame, fx1, fy1, fx2, fy2, (0, 165, 255), "FORKLIFT")

        worker_num = 0
        for (track_id, px1, py1, px2, py2, p_foot) in sorted(persons, key=lambda item: item[0]):
            is_operator = any(
                self._is_operator_inside((px1, py1, px2, py2), (fx1, fy1, fx2, fy2))
                for (fx1, fy1, fx2, fy2, _) in forklifts
            )

            if is_operator:
                self._draw_modern_box(frame, px1, py1, px2, py2, (255, 200, 0), "OPERATOR")
                continue

            worker_num += 1
            w_label = f"Worker {worker_num}"
            person_color = (16, 185, 129)
            closest_for_person = None

            for (fx1, fy1, fx2, fy2, f_foot) in forklifts:
                dist_px = math.hypot(p_foot[0] - f_foot[0], p_foot[1] - f_foot[1])
                dist_m = round(dist_px / self.pixels_per_meter, 1)

                if closest_for_person is None or dist_m < closest_for_person:
                    closest_for_person = dist_m
                if min_distance is None or dist_m < min_distance:
                    min_distance = dist_m

                if dist_m <= self.danger_distance_m:
                    is_alert = True
                    person_color = (0, 0, 255)
                    alert_details.append(f"Worker {worker_num}: {dist_m}m")
                    cv2.line(frame, f_foot, p_foot, (0, 0, 255), 2, cv2.LINE_AA)
                    cv2.circle(frame, p_foot, 4, (0, 0, 255), -1)

            box_text = f"{w_label} ({closest_for_person}m)" if closest_for_person is not None else w_label
            self._draw_modern_box(frame, px1, py1, px2, py2, person_color, box_text)

        status = "ALERT" if is_alert else "SAFE"

        # Sağ üst bilgi kartı
        overlay = frame.copy()
        x1, y1, x2, y2 = 575, 12, 948, 52
        cv2.rectangle(overlay, (x1, y1), (x2, y2), (15, 23, 42), -1)
        cv2.addWeighted(overlay, 0.78, frame, 0.22, 0, frame)
        accent_color = (0, 0, 255) if is_alert else (16, 185, 129)
        cv2.rectangle(frame, (x1, y1), (x2, y2), (51, 65, 85), 1)
        cv2.rectangle(frame, (x1, y1), (x1 + 4, y2), accent_color, -1)

        dist_label = f"{min_distance} m" if min_distance is not None else "N/A"
        info_text = f"Min Mesafe: {dist_label}  |  Durum: {status}"
        cv2.putText(frame, info_text, (x1 + 14, y1 + 26),
                    cv2.FONT_HERSHEY_DUPLEX, 0.52, (248, 250, 252), 1, cv2.LINE_AA)

        # Her tehlikedeki işçiyi yeni satırda (\n) gönder
        if is_alert and alert_details:
            metric_value = "\n".join(alert_details)
        elif min_distance is not None:
            metric_value = f"{min_distance} m"
        else:
            metric_value = "—"

        return frame, status, metric_value