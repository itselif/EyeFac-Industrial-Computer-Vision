import cv2
import json
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VIDEO_PATH = os.path.join(BASE_DIR, "sample_videos", "parking_demo.mp4")
OUTPUT_JSON = os.path.join(BASE_DIR, "parking_spots.json")

cap = cv2.VideoCapture(VIDEO_PATH)
ret, frame = cap.read()
cap.release()

if not ret:
    print(f"HATA: Video acilamadi -> {VIDEO_PATH}")
    exit()

base_frame = cv2.resize(frame, (960, 540))
spots = []
drawing = False
ix, iy = -1, -1
cx, cy = -1, -1

def mouse_callback(event, x, y, flags, param):
    global ix, iy, cx, cy, drawing, spots
    if event == cv2.EVENT_LBUTTONDOWN:
        drawing = True
        ix, iy = x, y
        cx, cy = x, y
    elif event == cv2.EVENT_MOUSEMOVE and drawing:
        cx, cy = x, y
    elif event == cv2.EVENT_LBUTTONUP:
        drawing = False
        x1, y1 = min(ix, x), min(iy, y)
        w, h = abs(x - ix), abs(y - iy)
        if w > 8 and h > 8:  # Çok minik yanlış tıklamaları yoksay
            spots.append([int(x1), int(y1), int(w), int(h)])

cv2.namedWindow("Park Yerlerini Sec")
cv2.setMouseCallback("Park Yerlerini Sec", mouse_callback)

print("KULLANIM:")
print("- Fare sol tusla basili tutup park yerini ciz (biraktigin an YESIL kutu kalici olur).")
print("- Yanlis cizersen 'z' tusuna basarak son kutuyu silebilirsin.")
print("- Isin bitince 's' veya 'ESC' tusuna basip kaydet ve cik.")

while True:
    display = base_frame.copy()

    # Kaydedilen tüm kutuları ekranda kalıcı olarak göster
    for idx, (x, y, w, h) in enumerate(spots, start=1):
        cv2.rectangle(display, (x, y), (x + w, y + h), (0, 255, 0), 2)
        cv2.putText(display, str(idx), (x + 2, y + 14),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 0), 1)

    # Şu an çizilmekte olan mavi kutuyu göster
    if drawing:
        cv2.rectangle(display, (ix, iy), (cx, cy), (255, 0, 0), 2)

    cv2.imshow("Park Yerlerini Sec", display)
    key = cv2.waitKey(20) & 0xFF

    if key == ord('z') and spots:
        spots.pop()  # Son çizilen kutuyu geri al
    elif key == 27 or key == ord('s'):  # ESC veya S ile kaydet ve çık
        break

cv2.destroyAllWindows()

with open(OUTPUT_JSON, "w") as f:
    json.dump(spots, f, indent=2)

print(f"Basarili! Toplam {len(spots)} park yeri kaydedildi.")