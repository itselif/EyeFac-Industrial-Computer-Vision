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
    name: "Production Line Counter & Jam Alert",
    badge: "ByteTrack + Debounce",
    metricLabel: "Items Counted",
    why: {
      title: "Persistent IDs with debounced line crossing",
      points: [
        "ByteTrack associates detections across frames, keeping stable IDs even for low-confidence boxes.",
        "Each ID is counted once when its centroid crosses the virtual line; a debounce window prevents double counts from jitter.",
        "If no crossing happens within the expected cycle time, a JAM alert fires so operators can react before backlog builds.",
      ],
    },
  },
];
