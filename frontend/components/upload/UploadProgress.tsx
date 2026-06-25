"use client";

import { STAGE_MAP } from "@/lib/stages";
import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";

type Props = {
  stage: string;
  status: string;
};

const ORDER = [
  "preprocessing",
  "voice_detection",
  "transcribing",
  "identifying_speakers",
  "analyzing_emotions",
  "classifying_intents",
  "extracting_entities",
  "finding_topics",
  "analyzing_voice",
  "classifying_sounds",
  "analyzing_silence",
  "profiling_behavior",
  "fusing_signals",
  "generating_insights",
  "finalizing",
];

export function UploadProgress({ stage, status }: Props) {
  const idx = ORDER.indexOf(stage);
  const pct = status === "done" ? 100 : idx >= 0 ? Math.min(97, Math.round(((idx + 1) / ORDER.length) * 100)) : 5;
  const def = STAGE_MAP[stage] || STAGE_MAP.preprocessing;
  const Icon = def.icon;

  return (
    <Card className="rounded-[10px] border-[var(--border)] bg-white p-6 shadow-none">
      <div className="flex flex-wrap items-center gap-3">
        <Icon className="h-6 w-6 text-[var(--primary)]" />
        <div>
          <p className="font-medium text-[var(--foreground)]">{def.label}</p>
          <p className="text-xs text-[var(--muted)]">Job status: {status}</p>
        </div>
        {def.gpu ? (
          <Badge variant="gpu" className="ml-auto text-[10px]">
            RTX 4050
          </Badge>
        ) : null}
      </div>
      <div className="mt-4">
        <Progress value={pct} />
      </div>
    </Card>
  );
}
