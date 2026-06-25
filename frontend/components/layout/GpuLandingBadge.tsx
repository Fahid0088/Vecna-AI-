"use client";

import { useEffect, useState } from "react";
import { Badge } from "@/components/ui/badge";
import type { GpuStatus } from "@/lib/types";

export function GpuLandingBadge() {
  const [gpu, setGpu] = useState<GpuStatus | null>(null);

  useEffect(() => {
    fetch("/api/gpu-status")
      .then((r) => r.json())
      .then(setGpu)
      .catch(() => setGpu(null));
  }, []);

  if (!gpu?.cuda_available) return null;

  return (
    <Badge variant="gpu" className="gap-1">
      Powered by {gpu.gpu_name || "CUDA GPU"}
    </Badge>
  );
}
