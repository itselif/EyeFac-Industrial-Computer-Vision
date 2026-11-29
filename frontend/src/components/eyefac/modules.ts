export type ModuleId = "proximity" | "sorting" | "counter";
export type SourceType = "sample" | "upload";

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
    name: "Forklift & Worker Proximity",
    badge: "Custom YOLO + ByteTrack",
    metricLabel: "Min Distance",
    why: {
      title: "Dual-Model Detection + ByteTrack + Cabin Geometry",
      points: [
        "Combines a custom fine-tuned forklift YOLO model with YOLOv11n + ByteTrack to assign persistent Worker IDs across frames.",
        "Filters out forklift drivers using cabin containment ratio and ground-elevation geometry so only floor workers trigger proximity alerts.",
        "Computes real-time ground-plane Euclidean distance per worker and lists individual breach distances on alert.",
      ],
    },
  },
  {
    id: "sorting",
    name: "Conveyor Parcel Sorting & Inspection",
    badge: "OpenCV + Homography + Centroid",
    metricLabel: "Counted Parcels",
    why: {
      title: "Bird's-Eye Homography + HSV Label Inspection + Directional Tracking",
      points: [
        "Applies a four-point perspective homography transform (warpPerspective) to map the angled conveyor belt into a rectified top-down plane, eliminating perspective distortion and background clutter.",
        "Segments shipping labels via HSV brightness thresholding with morphological closing, classifies packaging types (Carton Box, Blue Wrap, White Box, Dark Wrap), and checks label visibility (LABEL OK / SMALL LABEL).",
        "Links detections across frames via directional centroid matching (right-to-left motion filter) and assigns sequential parcel IDs (PKG-01, PKG-02...) upon crossing the virtual count line.",
      ],
    },
  },
  {
    id: "counter",
    name: "Smart Parking Occupancy Monitor",
    badge: "Classic OpenCV + ROI",
    metricLabel: "Empty Spots",
    why: {
      title: "Canny Edge Density + Hysteresis Filtering",
      points: [
        "Over 100 parking slots are mapped via custom ROI coordinates with inner-padding to ignore adjacent vehicle edges during minor camera jitter.",
        "Frames are converted to grayscale, smoothed with Gaussian blur, and processed with Canny edge detection to separate smooth asphalt from vehicle contours.",
        "Dual-threshold hysteresis (3.2% occupy / 2.0% free) and a 15-frame temporal filter eliminate pedestrian false positives and dark-vehicle flicker on pure CPU.",
      ],
    },
  },
];