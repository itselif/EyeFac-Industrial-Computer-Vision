import cv2
import json
import os
import numpy as np

class ParkingLotMonitor:
    def __init__(self):
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        json_path = os.path.join(base_dir, "parking_spots.json")
        
        with open(json_path, "r") as f:
            self.spots = json.load(f)

        # Küçük kutular ve koyu arabalar için optimize edilmiş eşikler
        self.occupy_threshold = 3.2   # Dolu sayılmak için kenar oranı (%)
        self.free_threshold = 2.0     # Tekrar boş sayılmak için düşmesi gereken oran (%)
        
        self.is_occupied = [False] * len(self.spots)
        self.occupied_counters = [0] * len(self.spots)
        self.confirm_frames = 15
        self.initialized = False

    def process_frame(self, frame):
        frame = cv2.resize(frame, (960, 540))

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        blur = cv2.GaussianBlur(gray, (5, 5), 1)
        edges = cv2.Canny(blur, 50, 150)

        free_count = 0
        total_spots = len(self.spots)

        for idx, (x, y, w, h) in enumerate(self.spots):
            pad = 2
            ix1, iy1 = x + pad, y + pad
            ix2, iy2 = x + w - pad, y + h - pad

            if ix2 <= ix1 or iy2 <= iy1:
                spot_edges = edges[y:y+h, x:x+w]
            else:
                spot_edges = edges[iy1:iy2, ix1:ix2]

            if spot_edges.size == 0:
                continue

            edge_pixels = np.count_nonzero(spot_edges)
            edge_ratio = (edge_pixels / spot_edges.size) * 100

            if not self.initialized:
                if edge_ratio >= self.occupy_threshold:
                    self.is_occupied[idx] = True
                    self.occupied_counters[idx] = self.confirm_frames
            else:
                if self.is_occupied[idx]:
                    if edge_ratio < self.free_threshold:
                        self.is_occupied[idx] = False
                        self.occupied_counters[idx] = 0
                else:
                    if edge_ratio >= self.occupy_threshold:
                        self.occupied_counters[idx] += 1
                        if self.occupied_counters[idx] >= self.confirm_frames:
                            self.is_occupied[idx] = True
                    else:
                        self.occupied_counters[idx] = 0

            if self.is_occupied[idx]:
                color = (0, 0, 255)  # Dolu (Kırmızı)
            else:
                free_count += 1
                color = (0, 255, 0)  # Boş (Yeşil)

            cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)

        self.initialized = True
        occupied_count = total_spots - free_count
        status = "ALERT" if free_count == 0 else "SAFE"

        # Sağ üst köşeye yarı saydam, modern bilgi kartı çiz (LIVE etiketiyle çakışmaz)
        overlay = frame.copy()
        x1, y1, x2, y2 = 555, 12, 948, 52
        cv2.rectangle(overlay, (x1, y1), (x2, y2), (15, 23, 42), -1)
        cv2.addWeighted(overlay, 0.78, frame, 0.22, 0, frame)

        # Kartın sol kenarına ince yeşil vurgu çizgisi ve ince çerçeve
        cv2.rectangle(frame, (x1, y1), (x2, y2), (51, 65, 85), 1)
        cv2.rectangle(frame, (x1, y1), (x1 + 4, y2), (16, 185, 129), -1)

        info_text = f"Bos: {free_count}  |  Dolu: {occupied_count}  |  Toplam: {total_spots}"
        cv2.putText(frame, info_text, (x1 + 14, y1 + 26),
                    cv2.FONT_HERSHEY_DUPLEX, 0.58, (248, 250, 252), 1, cv2.LINE_AA)

        return frame, status, free_count