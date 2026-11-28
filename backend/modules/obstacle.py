import cv2
import numpy as np

class EmergencyExitMonitor:
    def __init__(self):
        self.baseline_gray = None
        self.roi = (180, 140, 460, 360)
        self.threshold_ratio = 15.0

    def reset_baseline(self):
        self.baseline_gray = None

    def process_frame(self, frame):
        frame = cv2.resize(frame, (640, 480))
        x1, y1, x2, y2 = self.roi
        roi_frame = frame[y1:y2, x1:x2]

        gray = cv2.cvtColor(roi_frame, cv2.COLOR_BGR2GRAY)
        gray = cv2.GaussianBlur(gray, (21, 21), 0)

        if self.baseline_gray is None:
            self.baseline_gray = gray
            return frame, "SAFE", 0.0

        frame_delta = cv2.absdiff(self.baseline_gray, gray)
        _, thresh = cv2.threshold(frame_delta, 35, 255, cv2.THRESH_BINARY)

        changed_pixels = np.count_nonzero(thresh)
        total_pixels = thresh.size
        occupancy_percent = round((changed_pixels / total_pixels) * 100, 1)

        if occupancy_percent > self.threshold_ratio:
            status = "ALERT"
            color = (0, 0, 255)
            label = f"ACIL CIKIS TIKALI! (%{occupancy_percent})"
        else:
            status = "SAFE"
            color = (0, 255, 0)
            label = f"YOL ACIK (%{occupancy_percent})"

        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 3)
        cv2.putText(frame, label, (x1, y1 - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.65, color, 2)

        return frame, status, occupancy_percent