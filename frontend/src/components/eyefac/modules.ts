export type ModuleId = "proximity" | "obstacle" | "counter";
export type SourceType = "sample" | "upload" | "webcam";

export const API_BASE = "http://localhost:8000";

export interface ModuleInfo {
  id: ModuleId;
  name: string;
  badge: string;
  metricLabel: string;
  why: { title: string; points: string[] };
}

export const MODULES: ModuleInfo[] = [
  {
    id: "proximity",
    name: "Forklift & Pedestrian Proximity",
    badge: "YOLOv11 + Geometry",
    metricLabel: "Min Distance",
    why: {
      title: "Deep detection + planar geometry",
      points: [
        "YOLOv11 detects forklifts and people in each frame with high recall, even under motion blur and partial occlusion.",
        "Bounding-box foot points are projected onto the floor plane via a homography, turning pixel gaps into real-world metres.",
        "A configurable safety radius triggers an ALERT when any pedestrian enters a forklift's danger zone — no extra sensors required.",
      ],
    },
  },
  {
    id: "obstacle",
    name: "Emergency Exit Obstacle Check",
    badge: "Classic OpenCV",
    metricLabel: "Zone Occupancy",
    why: {
      title: "Baseline differencing, no training data",
      points: [
        "A clean reference frame of the exit zone is captured as the baseline (resettable at any time).",
        "Grayscale absdiff + Gaussian blur + thresholding and morphology isolate new objects inside the ROI polygon.",
        "If the changed area stays above threshold for N seconds, the exit is flagged as blocked. Lightweight enough for edge CPUs.",
      ],
    },
  },
  {
    id: "counter",
    name: "Smart Parking Occupancy Monitor",
    badge: "Classic OpenCV + ROI",
    metricLabel: "Empty Spots",
    why: {
      title: "Canny edge density + hysteresis filtering",
      points: [
        "Over 100 parking slots are mapped via custom ROI coordinates with inner-padding to ignore adjacent vehicle edges during minor camera jitter.",
        "Frames are converted to grayscale, smoothed with Gaussian blur, and processed with Canny edge detection to separate smooth asphalt from vehicle contours.",
        "Dual-threshold hysteresis (3.2% occupy / 2.0% free) and a 15-frame temporal filter eliminate pedestrian false positives and dark-vehicle flicker on pure CPU.",
      ],
    },
  },
];