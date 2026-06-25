"use client";

import { useEffect, useState } from "react";
import type { GpuStatus } from "@/lib/types";
import { STAGE_MAP } from "@/lib/stages";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

type Props = {
  poll?: boolean;
  stage?: string;
};

export function GpuStatusCard({ poll, stage }: Props) {
  const [data, setData] = useState<GpuStatus | null>(null);

  useEffect(() => {
    let id: ReturnType<typeof setInterval>;
    const load = () =>
      fetch("/api/gpu-status")
        .then((r) => r.json())
        .then(setData)
        .catch(() => {});
    load();
    if (poll) id = setInterval(load, 5000);
    return () => id && clearInterval(id);
  }, [poll]);

  if (!data) return null;

  const total = data.vram_total_gb || 1;
  const used = data.vram_used_gb || 0;
  const pct = Math.min(100, (used / total) * 100);
  const barColor = used < 4 ? "#2D7A4F" : used < 5.5 ? "#B87A00" : "#C0392B";
  const stageLabel = stage ? STAGE_MAP[stage]?.label || stage : "";

  return (
    <Card className="rounded-[10px] border-[var(--border)] shadow-none">
      <CardHeader className="flex flex-row items-center justify-between pb-2">
        <CardTitle className="text-base font-semibold">GPU status</CardTitle>
        <span className="relative flex h-3 w-3">
          {data.cuda_available ? (
            <>
              <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-[var(--primary)] opacity-40" />
              <span className="relative inline-flex h-3 w-3 rounded-full bg-[var(--primary)]" />
            </>
          ) : (
            <span className="h-3 w-3 rounded-full bg-[var(--muted)]" />
          )}
        </span>
      </CardHeader>
      <CardContent className="space-y-3 text-sm">
        <div className="font-medium text-[var(--foreground)]">{data.gpu_name}</div>
        {stageLabel ? <p className="text-xs text-[var(--muted)]">Stage: {stageLabel}</p> : null}
        <div>
          <div className="mb-1 flex justify-between text-xs text-[var(--muted)]">
            <span>VRAM</span>
            <span>
              {used.toFixed(2)} / {total.toFixed(1)} GB
            </span>
          </div>
          <div className="h-3 overflow-hidden rounded-full bg-[var(--accent)]">
            <div className="h-full rounded-full transition-all" style={{ width: `${pct}%`, backgroundColor: barColor }} />
          </div>
        </div>
        <p className="text-[11px] text-[var(--muted)]">
          CUDA {data.cuda_version || "—"} · PyTorch {data.pytorch_version || "—"}
        </p>
      </CardContent>
    </Card>
  );
}
