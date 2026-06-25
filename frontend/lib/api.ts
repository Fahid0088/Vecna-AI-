import type { GpuStatus, JobApiResponse } from "./types";

function backendBase(): string {
  return (process.env.NEXT_PUBLIC_BACKEND_URL || "http://localhost:8000").replace(/\/+$/, "");
}

export async function uploadAudio(file: File): Promise<{ job_id: string }> {
  const fd = new FormData();
  fd.append("file", file);
  const res = await fetch("/api/upload", { method: "POST", body: fd });
  if (!res.ok) throw new Error("Upload failed");
  return res.json();
}

export async function fetchJob(jobId: string): Promise<JobApiResponse> {
  const res = await fetch(`/api/job/${jobId}`, { cache: "no-store" });
  if (!res.ok) throw new Error("Job fetch failed");
  return res.json();
}

export async function fetchGpuStatusDirect(): Promise<GpuStatus> {
  const res = await fetch(`${backendBase()}/gpu-status`, { cache: "no-store" });
  if (!res.ok) throw new Error("GPU status failed");
  return res.json();
}

export async function fetchGpuStatusProxied(): Promise<GpuStatus> {
  const res = await fetch("/api/gpu-status", { cache: "no-store" });
  if (!res.ok) throw new Error("GPU proxy failed");
  return res.json();
}

export function websocketStreamUrl(): string {
  const b = backendBase().replace(/^http/, "ws");
  return `${b}/ws/stream`;
}
