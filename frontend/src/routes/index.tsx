import { createFileRoute } from "@tanstack/react-router";
import { useEffect, useRef, useState } from "react";
import {
  Activity, AlertTriangle, Camera, ChevronDown, Eye, Film, Gauge, Info, Play,
  RotateCcw, ShieldCheck, Square, Upload, Video,
} from "lucide-react";
import { API_BASE, MODULES, type ModuleId, type SourceType } from "@/components/eyefac/modules";

export const Route = createFileRoute("/")({
  head: () => ({
    meta: [
      { title: "EyeFac — Industrial Computer Vision & Safety Analytics" },
      { name: "description", content: "Live CV safety dashboard: forklift proximity, exit obstruction and smart parking occupancy." },
      { property: "og:title", content: "EyeFac — Industrial Computer Vision & Safety Analytics" },
      { property: "og:description", content: "Live CV safety dashboard: forklift proximity, exit obstruction and smart parking occupancy." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: Index,
});

interface Status {
  status?: string;
  count?: number;
  distance?: number;
  metric?: number | string;
  fps?: number;
  alerts?: { time?: string; timestamp?: string; message?: string }[];
}
interface LogEntry { time: string; message: string; level: "alert" | "info" }

const SOURCES: { id: SourceType; label: string; icon: typeof Film }[] = [
  { id: "sample", label: "Sample Demo Video", icon: Film },
  { id: "upload", label: "Upload Video File", icon: Upload },
];

const now = () => new Date().toLocaleTimeString([], { hour12: false });

function Index() {
  const [moduleId, setModuleId] = useState<ModuleId>("counter");
  const [source, setSource] = useState<SourceType>("sample");
  const [running, setRunning] = useState(false);
  const [streamKey, setStreamKey] = useState(0);
  const [connected, setConnected] = useState(false);
  const [status, setStatus] = useState<Status>({});
  const [log, setLog] = useState<LogEntry[]>([]);
  const [whyOpen, setWhyOpen] = useState(true);
  const [fileName, setFileName] = useState<string | null>(null);
  const lastStatus = useRef<string | undefined>(undefined);
  const mod = MODULES.find((m) => m.id === moduleId) ?? MODULES[0]!;

  // Güncel mimariye uygun teknik açıklama (özellikle Forklift Proximity modülü için)
  const whyContent = moduleId === "proximity"
    ? {
        badge: "Custom YOLO + YOLOv11n + ByteTrack",
        title: "Dual-Model Forklift & Worker Proximity Analytics",
        points: [
          "Uses a dedicated fine-tuned YOLO model for forklifts paired with YOLOv11n + ByteTrack for persistent Worker ID tracking.",
          "Applies cabin containment & ground-elevation geometry to isolate forklift operators from floor pedestrians.",
          "Computes real-time ground-plane Euclidean distance per worker and flags individual breach distances on alert.",
        ],
      }
    : {
        badge: mod.badge,
        title: mod.why.title,
        points: mod.why.points,
      };

  const availableSources = moduleId === "counter"
    ? SOURCES.filter((s) => s.id === "sample")
    : SOURCES;

  const addLog = (message: string, level: LogEntry["level"] = "info") =>
    setLog((l) => [{ time: now(), message, level }, ...l].slice(0, 40));

  useEffect(() => {
    let alive = true;
    const tick = async () => {
      try {
        const r = await fetch(`${API_BASE}/status`);
        if (!r.ok) throw new Error();
        const d = (await r.json()) as Status;
        if (!alive) return;
        setConnected(true);
        if (running) {
          setStatus(d);
          const s = d.status?.toUpperCase();
          if (s === "ALERT" && lastStatus.current !== "ALERT") addLog(`${mod.name}: ALERT raised`, "alert");
          lastStatus.current = s;
        }
      } catch {
        if (alive) setConnected(false);
      }
    };
    void tick();
    const id = setInterval(tick, 1000);
    return () => { alive = false; clearInterval(id); };
  }, [mod.name, running]);

  const start = () => {
    setRunning(true);
    setStreamKey((k) => k + 1);
    addLog(`Started ${mod.name} (${source})`);
  };

  const stop = () => {
    setRunning(false);
    setStatus({});
    lastStatus.current = undefined;
    addLog("Analysis stopped");
  };

  const reset = async () => {
    try {
      await fetch(`${API_BASE}/reset/${moduleId}`, { method: "POST" });
      addLog(`Baseline / counter reset for ${moduleId}`);
    } catch {
      addLog("Reset failed — backend unreachable", "alert");
    }
  };

  const uploadFile = async (f: File) => {
    setFileName(f.name);
    const fd = new FormData(); fd.append("file", f);
    try { await fetch(`${API_BASE}/upload`, { method: "POST", body: fd }); addLog(`Uploaded ${f.name}`); }
    catch { addLog("Upload failed — backend unreachable", "alert"); }
  };

  const isAlert = running && status.status?.toUpperCase() === "ALERT";
  const metric = running ? (status.distance ?? status.count ?? status.metric) : undefined;
  const isWorkerAlertList = typeof metric === "string" && metric.includes("Worker");

  const alerts: LogEntry[] = [
    ...(status.alerts ?? []).map((a) => ({ time: a.time ?? a.timestamp ?? "", message: a.message ?? "Alert", level: "alert" as const })),
    ...log,
  ];

  return (
    <div className="min-h-screen bg-background font-sans text-foreground">
      <div className="h-1 w-full" style={{ background: "var(--hazard-stripes)" }} />
      <header className="flex flex-wrap items-center justify-between gap-3 border-b border-border px-5 py-3">
        <div className="flex items-center gap-3">
          <div className="grid size-10 place-items-center rounded-md bg-primary text-primary-foreground"><Eye className="size-6" /></div>
          <div>
            <h1 className="text-xl font-bold tracking-tight">Eye<span className="text-primary">Fac</span></h1>
            <p className="text-xs text-muted-foreground">Industrial Computer Vision & Safety Analytics</p>
          </div>
        </div>
        <div className="flex items-center gap-3">
          <span className={`inline-flex items-center gap-2 rounded-full border px-3 py-1 font-mono text-xs ${connected ? "border-success/40 bg-success/10 text-success" : "border-primary/40 bg-primary/10 text-primary"}`}>
            <span className={`size-2 rounded-full ${connected ? "animate-pulse bg-success" : "bg-primary"}`} />
            {connected ? "API Connected" : "Ready · awaiting API"}
          </span>
          <span title={`Backend: ${API_BASE}`} className="inline-flex items-center gap-1.5 font-mono text-xs text-muted-foreground">
            <Info className="size-4" /> {API_BASE.replace("http://", "")}
          </span>
        </div>
      </header>

      <div className="grid gap-4 p-4 lg:grid-cols-[260px_minmax(0,1fr)_320px]">
        <aside className="space-y-2">
          <p className="px-1 font-mono text-[11px] uppercase tracking-widest text-muted-foreground">Vision Modules</p>
          {MODULES.map((m, i) => {
            const active = m.id === moduleId;
            const displayBadge = m.id === "proximity" ? "Custom YOLO + ByteTrack" : m.badge;
            return (
              <button
                key={m.id}
                onClick={() => {
                  setModuleId(m.id);
                  stop();
                  if (m.id === "counter") setSource("sample");
                }}
                className={`w-full rounded-lg border p-3 text-left transition-colors ${active ? "border-primary bg-card" : "border-border bg-muted hover:bg-card"}`}
              >
                <div className="flex items-start gap-2">
                  <span className={`font-mono text-xs ${active ? "text-primary" : "text-muted-foreground"}`}>0{i + 1}</span>
                  <div className="min-w-0">
                    <p className="text-sm font-semibold leading-snug">{m.name}</p>
                    <span className="mt-2 inline-block rounded border border-border bg-background px-1.5 py-0.5 font-mono text-[10px] text-muted-foreground">{displayBadge}</span>
                  </div>
                </div>
              </button>
            );
          })}
        </aside>

        <main className="min-w-0 space-y-3">
          <div className="flex flex-wrap gap-1 rounded-lg border border-border bg-muted p-1">
            {availableSources.map(({ id, label, icon: Icon }) => (
              <button key={id} onClick={() => { setSource(id); stop(); }}
                className={`flex flex-1 items-center justify-center gap-2 rounded-md px-3 py-2 text-sm font-medium transition-colors ${source === id ? "bg-card text-primary" : "text-muted-foreground hover:text-foreground"}`}>
                <Icon className="size-4" /> {label}
              </button>
            ))}
          </div>
          {source === "upload" && moduleId !== "counter" && (
            <label className="flex cursor-pointer items-center gap-2 rounded-lg border border-dashed border-border bg-muted px-4 py-3 text-sm text-muted-foreground hover:border-primary">
              <Upload className="size-4" /> {fileName ?? "Choose a video file (.mp4, .avi, .mov)"}
              <input type="file" accept="video/*" className="hidden" onChange={(e) => { const f = e.target.files?.[0]; if (f) void uploadFile(f); }} />
            </label>
          )}

          <div className="relative aspect-video overflow-hidden rounded-lg border border-border bg-muted">
            {running ? (
              <img key={streamKey} src={`${API_BASE}/video_feed/${moduleId}?source=${source}`} alt={`${mod.name} live stream`}
                className="size-full object-contain" onError={() => addLog("Stream unavailable — is the backend running?", "alert")} />
            ) : (
              <div className="grid size-full place-items-center text-center">
                <div>
                  <Video className="mx-auto size-12 text-muted-foreground" />
                  <p className="mt-3 font-semibold">Stream idle</p>
                  <p className="text-sm text-muted-foreground">Press Start Analysis to run {whyContent.badge}</p>
                </div>
              </div>
            )}
            <div className="absolute left-3 top-3 flex gap-2 font-mono text-[11px]">
              <span className={`rounded px-2 py-0.5 ${running ? "bg-destructive text-destructive-foreground" : "bg-background/80 text-muted-foreground"}`}>{running ? "● LIVE" : "OFFLINE"}</span>
              <span className="rounded bg-background/80 px-2 py-0.5 text-muted-foreground">{moduleId} / {source}</span>
            </div>
          </div>

          <div className="flex flex-wrap gap-2">
            <button onClick={start} disabled={running} className="inline-flex items-center gap-2 rounded-md bg-primary px-4 py-2 text-sm font-semibold text-primary-foreground hover:bg-primary/90 disabled:opacity-50">
              <Play className="size-4" /> Start Analysis
            </button>
            <button onClick={stop} disabled={!running} className="inline-flex items-center gap-2 rounded-md bg-destructive px-4 py-2 text-sm font-semibold text-destructive-foreground hover:bg-destructive/90 disabled:opacity-50">
              <Square className="size-4" /> Stop
            </button>
            {moduleId !== "counter" && (
              <button onClick={reset} className="inline-flex items-center gap-2 rounded-md border border-border bg-card px-4 py-2 text-sm font-semibold hover:bg-accent">
                <RotateCcw className="size-4" /> Reset Baseline / Counter
              </button>
            )}
          </div>
        </main>

        <aside className="space-y-3">
          <p className="px-1 font-mono text-[11px] uppercase tracking-widest text-muted-foreground">Live Telemetry</p>
          <div className={`rounded-lg border p-4 ${isAlert ? "border-destructive bg-destructive/15" : "border-success/40 bg-success/10"}`}>
            <p className="text-xs text-muted-foreground">Status</p>
            <p className={`mt-1 flex items-center gap-2 text-2xl font-bold ${isAlert ? "text-destructive" : "text-success"}`}>
              {isAlert ? <AlertTriangle className="size-6" /> : <ShieldCheck className="size-6" />}{isAlert ? "ALERT" : "SAFE"}
            </p>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div className="rounded-lg border border-border bg-card p-4">
              <p className="flex items-center gap-1 text-xs text-muted-foreground"><Activity className="size-3" /> {mod.metricLabel}</p>
              <p
                className={`mt-1 whitespace-pre-line font-mono font-semibold ${
                  isWorkerAlertList ? "text-xs leading-relaxed text-destructive" : "text-2xl"
                }`}
              >
                {metric ?? "—"}
                {moduleId === "proximity" && typeof metric === "number" ? (
                  <span className="text-sm text-muted-foreground"> m</span>
                ) : null}
              </p>
            </div>
            <div className="rounded-lg border border-border bg-card p-4">
              <p className="flex items-center gap-1 text-xs text-muted-foreground"><Gauge className="size-3" /> FPS</p>
              <p className="mt-1 font-mono text-2xl font-semibold text-primary">{running && status.fps != null ? status.fps.toFixed(1) : "—"}</p>
            </div>
          </div>

          <div className="rounded-lg border border-border bg-card">
            <p className="border-b border-border px-4 py-2 text-sm font-semibold">Recent Alert Log</p>
            <ul className="max-h-56 overflow-y-auto">
              {alerts.length === 0 && <li className="px-4 py-4 text-sm text-muted-foreground">No events yet.</li>}
              {alerts.map((a, i) => (
                <li key={i} className="flex gap-3 border-b border-border/50 px-4 py-2 text-xs last:border-0">
                  <span className="shrink-0 font-mono text-muted-foreground">{a.time}</span>
                  <span className={a.level === "alert" ? "text-destructive" : ""}>{a.message}</span>
                </li>
              ))}
            </ul>
          </div>

          <div className="rounded-lg border border-primary/40 bg-card">
            <button onClick={() => setWhyOpen((o) => !o)} className="flex w-full items-center justify-between px-4 py-3 text-left text-sm font-semibold">
              <span className="flex items-center gap-2"><Info className="size-4 text-primary" /> Why This Method?</span>
              <ChevronDown className={`size-4 transition-transform ${whyOpen ? "rotate-180" : ""}`} />
            </button>
            {whyOpen && (
              <div className="space-y-2 px-4 pb-4 text-sm">
                <p className="font-mono text-xs text-primary">{whyContent.badge} — {whyContent.title}</p>
                <ul className="list-disc space-y-1.5 pl-4 text-muted-foreground">
                  {whyContent.points.map((p) => <li key={p}>{p}</li>)}
                </ul>
              </div>
            )}
          </div>
        </aside>
      </div>
    </div>
  );
}