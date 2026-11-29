import cv2
import math
import numpy as np


class ConveyorSortingMonitor:

    def __init__(self):

        # ==========================================
        # FRAME SETTINGS
        # ==========================================

        self.frame_w = 960
        self.frame_h = 540

        # ==========================================
        # PERSPECTIVE TRANSFORMATION
        # ==========================================

        # Konveyorun yaklaşık dört köşesi:
        # Sol arka - Sağ arka - Sağ ön - Sol ön
        self.src_pts = np.array([
            [0, 125],
            [959, 205],
            [959, 365],
            [0, 270]
        ], dtype=np.float32)

        self.warp_w = 500
        self.warp_h = 260

        self.dst_pts = np.array([
            [0, 0],
            [self.warp_w, 0],
            [self.warp_w, self.warp_h],
            [0, self.warp_h]
        ], dtype=np.float32)

        self.M = cv2.getPerspectiveTransform(
            self.src_pts,
            self.dst_pts
        )

        self.M_inv = cv2.getPerspectiveTransform(
            self.dst_pts,
            self.src_pts
        )

        # ==========================================
        # COUNTING SETTINGS
        # ==========================================

        # Koliler sağdan sola hareket ediyor.
        self.count_line_x = 250

        self.tracks = {}
        self.next_track_id = 1

        self.total_counted = 0
        self.review_count = 0

        # Takip ayarları
        self.max_missed = 20
        self.max_match_distance = 145

        # ==========================================
        # DETECTION SETTINGS
        # ==========================================

        self.min_label_area = 420
        self.max_label_area = 25000

        self.box_w = 105
        self.box_h = 125

        # Yakın tespitleri birleştirme mesafesi.
        self.merge_distance = 55

    # ==============================================
    # RESET
    # ==============================================

    def reset(self):

        self.tracks.clear()
        self.next_track_id = 1
        self.total_counted = 0
        self.review_count = 0

    # ==============================================
    # FRAME RESIZE
    # ==============================================

    def _fit_to_canvas(self, frame):

        h, w = frame.shape[:2]

        scale = min(
            self.frame_w / w,
            self.frame_h / h
        )

        new_w = int(w * scale)
        new_h = int(h * scale)

        resized = cv2.resize(
            frame,
            (new_w, new_h)
        )

        canvas = np.zeros(
            (self.frame_h, self.frame_w, 3),
            dtype=np.uint8
        )

        x_offset = (self.frame_w - new_w) // 2
        y_offset = (self.frame_h - new_h) // 2

        canvas[
            y_offset:y_offset + new_h,
            x_offset:x_offset + new_w
        ] = resized

        return canvas

    # ==============================================
    # NEARBY DETECTIONS
    # ==============================================

    def _merge_nearby_boxes(self, raw_dets):

        if not raw_dets:
            return []

        raw_dets = sorted(
            raw_dets,
            key=lambda d: d["area"],
            reverse=True
        )

        merged = []

        for det in raw_dets:

            cx, cy = det["center"]
            duplicate = False

            for existing in merged:

                ex, ey = existing["center"]
                distance = math.hypot(cx - ex, cy - ey)

                if distance < self.merge_distance:
                    duplicate = True
                    break

            if not duplicate:
                merged.append(det)

        return merged

    # ==============================================
    # PARCEL TYPE CLASSIFICATION
    # ==============================================

    def _classify_parcel(self, roi_hsv):

        if roi_hsv.size == 0:
            return "Unknown"

        roi_px = max(roi_hsv.shape[0] * roi_hsv.shape[1], 1)

        cardboard_px = np.count_nonzero(
            cv2.inRange(roi_hsv, (8, 42, 70), (28, 235, 245))
        )

        blue_px = np.count_nonzero(
            cv2.inRange(roi_hsv, (95, 65, 60), (132, 255, 255))
        )

        white_px = np.count_nonzero(
            cv2.inRange(roi_hsv, (0, 0, 180), (180, 60, 255))
        )

        if cardboard_px / roi_px > 0.16:
            return "Carton Box"
        elif blue_px / roi_px > 0.16:
            return "Blue Wrap"
        elif white_px / roi_px > 0.52:
            return "White Box"

        return "Dark Wrap"

    # ==============================================
    # LABEL-BASED PARCEL DETECTION
    # ==============================================

    def _segment_topdown_parcels(self, warped_bgr):

        blurred = cv2.GaussianBlur(warped_bgr, (5, 5), 0)
        hsv = cv2.cvtColor(blurred, cv2.COLOR_BGR2HSV)

        # Yalnızca kuşbakışı konveyör alanı.
        valid_zone = np.zeros((self.warp_h, self.warp_w), dtype=np.uint8)
        valid_zone[12:self.warp_h - 12, 8:self.warp_w - 8] = 255

        # Beyaz etiket maskesi.
        label_mask = cv2.inRange(hsv, (0, 0, 185), (180, 62, 255))
        label_mask = cv2.bitwise_and(label_mask, valid_zone)

        # Etiket alanlarını birleştir.
        label_mask = cv2.morphologyEx(
            label_mask,
            cv2.MORPH_CLOSE,
            cv2.getStructuringElement(cv2.MORPH_RECT, (17, 17))
        )

        label_mask = cv2.morphologyEx(
            label_mask,
            cv2.MORPH_OPEN,
            cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
        )

        contours, _ = cv2.findContours(
            label_mask,
            cv2.RETR_EXTERNAL,
            cv2.CHAIN_APPROX_SIMPLE
        )

        raw_dets = []

        for cnt in contours:

            area = cv2.contourArea(cnt)

            if area < self.min_label_area or area > self.max_label_area:
                continue

            lx, ly, lw, lh = cv2.boundingRect(cnt)
            cx = lx + lw // 2
            cy = ly + lh // 2

            if cy < 12 or cy > self.warp_h - 12:
                continue

            x1 = max(4, cx - self.box_w // 2)
            y1 = max(12, cy - self.box_h // 2)
            x2 = min(self.warp_w - 4, cx + self.box_w // 2)
            y2 = min(self.warp_h - 4, cy + self.box_h // 2)

            roi_hsv = hsv[y1:y2, x1:x2]

            if roi_hsv.size == 0:
                continue

            p_type = self._classify_parcel(roi_hsv)
            l_status = "LABEL OK" if area >= 700 else "SMALL LABEL"

            raw_dets.append({
                "bbox": (x1, y1, x2, y2),
                "center": (cx, cy),
                "area": area,
                "type": p_type,
                "label": l_status
            })

        return self._merge_nearby_boxes(raw_dets)

    # ==============================================
    # TRACKING
    # ==============================================

    def _update_tracks(self, detections):

        for tid in list(self.tracks.keys()):
            self.tracks[tid]["missed"] += 1
            if self.tracks[tid]["missed"] > self.max_missed:
                del self.tracks[tid]

        matched_tracks = set()
        results = []

        # Sağdan sola hareket sırasına göre işle.
        detections = sorted(
            detections,
            key=lambda d: d["center"][0],
            reverse=True
        )

        for det in detections:

            cx, cy = det["center"]
            best_id = None
            best_dist = self.max_match_distance

            for tid, tr in self.tracks.items():

                if tid in matched_tracks:
                    continue

                px, py = tr["center"]
                dx = cx - px
                dy = cy - py

                if dx > 35:
                    continue

                dist = math.hypot(dx, dy)

                if dist < best_dist:
                    best_dist = dist
                    best_id = tid

            if best_id is None:

                best_id = self.next_track_id
                self.next_track_id += 1

                self.tracks[best_id] = {
                    "center": (cx, cy),
                    "previous_x": cx,
                    "start_cx": cx,
                    "missed": 0,
                    "hits": 1,
                    "pkg_num": None,
                    "counted": False,
                    "type": det["type"],
                    "label": det["label"],
                    "bbox": det["bbox"]
                }

            else:

                tr = self.tracks[best_id]
                tr["previous_x"] = tr["center"][0]
                tr["center"] = (cx, cy)
                tr["missed"] = 0
                tr["hits"] += 1
                tr["type"] = det["type"]
                tr["label"] = det["label"]
                tr["bbox"] = det["bbox"]

            matched_tracks.add(best_id)
            tr = self.tracks[best_id]

            if tr["hits"] >= 2:
                results.append((best_id, det, tr))

        return results

    # ==============================================
    # PERSPECTIVE PROJECTION
    # ==============================================

    def _project_3d_box_to_camera(self, x1, y1, x2, y2):

        pts = np.array([[
            [x1, y1],
            [x2, y1],
            [x2, y2],
            [x1, y2]
        ]], dtype=np.float32)

        cam_pts = cv2.perspectiveTransform(pts, self.M_inv)[0].astype(np.int32)
        cam_pts[:, 0] = np.clip(cam_pts[:, 0], 0, self.frame_w - 1)
        cam_pts[:, 1] = np.clip(cam_pts[:, 1], 0, self.frame_h - 1)

        bx1, by1 = cam_pts.min(axis=0)
        bx2, by2 = cam_pts.max(axis=0)

        box_w = max(bx2 - bx1, 20)
        lift = int(box_w * 0.30)

        bx1 = max(2, int(bx1))
        by1 = max(2, int(by1) - lift)
        bx2 = min(self.frame_w - 3, int(bx2))
        by2 = min(self.frame_h - 3, int(by2) + 4)

        return cam_pts, (bx1, by1, bx2, by2)

    # ==============================================
    # HUD DRAWING
    # ==============================================

    def _draw_hud_box(self, frame, x1, y1, x2, y2, color, title, subtitle):

        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 1)

        c_len = min(
            14,
            max((x2 - x1) // 3, 1),
            max((y2 - y1) // 3, 1)
        )
        t = 2

        cv2.line(frame, (x1, y1), (x1 + c_len, y1), color, t)
        cv2.line(frame, (x1, y1), (x1, y1 + c_len), color, t)
        cv2.line(frame, (x2, y1), (x2 - c_len, y1), color, t)
        cv2.line(frame, (x2, y1), (x2, y1 + c_len), color, t)
        cv2.line(frame, (x1, y2), (x1 + c_len, y2), color, t)
        cv2.line(frame, (x1, y2), (x1, y2 - c_len), color, t)
        cv2.line(frame, (x2, y2), (x2 - c_len, y2), color, t)
        cv2.line(frame, (x2, y2), (x2, y2 - c_len), color, t)

        text = f"{title} | {subtitle}"
        (tw, th), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_DUPLEX, 0.38, 1)

        ly1 = max(y1 - th - 8, 4)
        text_x2 = min(x1 + tw + 10, self.frame_w - 1)

        cv2.rectangle(frame, (x1, ly1), (text_x2, ly1 + th + 6), (15, 23, 42), -1)
        cv2.rectangle(frame, (x1, ly1), (x1 + 3, ly1 + th + 6), color, -1)

        cv2.putText(
            frame,
            text,
            (x1 + 6, ly1 + th + 2),
            cv2.FONT_HERSHEY_DUPLEX,
            0.38,
            (248, 250, 252),
            1,
            cv2.LINE_AA
        )

    # ==============================================
    # MAIN FRAME PROCESSING
    # ==============================================

    def process_frame(self, frame):

        frame = self._fit_to_canvas(frame)

        warped = cv2.warpPerspective(
            frame,
            self.M,
            (self.warp_w, self.warp_h)
        )

        detections = self._segment_topdown_parcels(warped)
        tracked = self._update_tracks(detections)

        topdown_vis = warped.copy()

        cv2.line(
            topdown_vis,
            (self.count_line_x, 0),
            (self.count_line_x, self.warp_h),
            (56, 189, 248),
            3
        )

        cv2.polylines(
            frame,
            [self.src_pts.astype(np.int32)],
            True,
            (100, 116, 139),
            2,
            cv2.LINE_AA
        )

        line_pts = np.array([[
            [self.count_line_x, 0],
            [self.count_line_x, self.warp_h]
        ]], dtype=np.float32)

        cam_line = cv2.perspectiveTransform(line_pts, self.M_inv)[0].astype(np.int32)

        cv2.line(frame, tuple(cam_line[0]), tuple(cam_line[1]), (56, 189, 248), 2, cv2.LINE_AA)

        cv2.putText(
            frame,
            "COUNT LINE",
            (max(5, cam_line[0][0] - 35), max(15, cam_line[0][1] - 8)),
            cv2.FONT_HERSHEY_DUPLEX,
            0.40,
            (56, 189, 248),
            1,
            cv2.LINE_AA
        )

        for tid, det, tr in tracked:

            x1, y1, x2, y2 = det["bbox"]
            cx, cy = det["center"]
            p_type = tr["type"]
            l_status = tr["label"]

            previous_x = tr["previous_x"]
            crossed_line = (previous_x > self.count_line_x and cx <= self.count_line_x)

            if not tr["counted"] and crossed_line:
                self.total_counted += 1
                tr["pkg_num"] = self.total_counted
                tr["counted"] = True
                if l_status != "LABEL OK":
                    self.review_count += 1

            is_ok = (l_status == "LABEL OK")
            color = (16, 185, 129) if is_ok else (0, 165, 255)

            if tr["pkg_num"] is not None:
                tag_title = f"PKG-{tr['pkg_num']:02d} ({p_type})"
                short_tag = f"#{tr['pkg_num']:02d}"
            else:
                tag_title = f"QUEUE ({p_type})"
                short_tag = "Q"

            cv2.rectangle(topdown_vis, (x1, y1), (x2, y2), color, 2)
            cv2.circle(topdown_vis, (cx, cy), 4, (0, 255, 255), -1)

            cv2.putText(
                topdown_vis,
                short_tag,
                (x1 + 4, max(y1 + 18, 15)),
                cv2.FONT_HERSHEY_DUPLEX,
                0.45,
                color,
                1,
                cv2.LINE_AA
            )

            cam_poly, (bx1, by1, bx2, by2) = self._project_3d_box_to_camera(x1, y1, x2, y2)
            cv2.polylines(frame, [cam_poly], True, color, 1, cv2.LINE_AA)
            self._draw_hud_box(frame, bx1, by1, bx2, by2, color, tag_title, l_status)

        # Bird's-Eye Picture-in-Picture
        pip_w = 280
        pip_h = 145
        pip = cv2.resize(topdown_vis, (pip_w, pip_h))

        px1 = self.frame_w - pip_w - 14
        py1 = self.frame_h - pip_h - 14

        frame[py1:py1 + pip_h, px1:px1 + pip_w] = pip

        cv2.rectangle(frame, (px1, py1), (px1 + pip_w, py1 + pip_h), (56, 189, 248), 1)
        cv2.rectangle(frame, (px1, py1 - 18), (px1 + 155, py1), (15, 23, 42), -1)

        cv2.putText(
            frame,
            "BIRD'S-EYE WARP",
            (px1 + 6, py1 - 5),
            cv2.FONT_HERSHEY_DUPLEX,
            0.36,
            (56, 189, 248),
            1,
            cv2.LINE_AA
        )

        # Information Panel
        overlay = frame.copy()
        cv2.rectangle(overlay, (555, 12), (948, 52), (15, 23, 42), -1)
        cv2.addWeighted(overlay, 0.78, frame, 0.22, 0, frame)
        cv2.rectangle(frame, (555, 12), (948, 52), (51, 65, 85), 1)
        cv2.rectangle(frame, (555, 12), (559, 52), (56, 189, 248), -1)

        info_text = f"Sayilan: {self.total_counted} | Etiket Kontrol: {self.review_count}"

        cv2.putText(
            frame,
            info_text,
            (568, 38),
            cv2.FONT_HERSHEY_DUPLEX,
            0.50,
            (248, 250, 252),
            1,
            cv2.LINE_AA
        )

        status = "ALERT" if self.review_count > 0 else "SAFE"
        return frame, status, f"{self.total_counted} pcs"