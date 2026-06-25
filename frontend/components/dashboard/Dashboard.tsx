"use client";

import type { JobResult } from "@/lib/types";
import { formatTime } from "@/lib/utils";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { AcousticFeaturesChart } from "@/components/dashboard/AcousticFeaturesChart";
import { ActionItemsCard } from "@/components/dashboard/ActionItemsCard";
import { DealReadinessMeter } from "@/components/dashboard/DealReadinessMeter";
import { EmotionDistributionChart } from "@/components/dashboard/EmotionDistributionChart";
import { EmotionTimelineChart } from "@/components/dashboard/EmotionTimelineChart";
import { GpuStatusCard } from "@/components/dashboard/GpuStatusCard";
import { KeyMomentsTimeline } from "@/components/dashboard/KeyMomentsTimeline";
import { KeyPhrasesCard } from "@/components/dashboard/KeyPhrasesCard";
import { MeetingSummaryCard } from "@/components/dashboard/MeetingSummaryCard";
import { RiskFlagsCard } from "@/components/dashboard/RiskFlagsCard";
import { SilenceAnnotationChart } from "@/components/dashboard/SilenceAnnotationChart";
import { SoundEventsTimeline } from "@/components/dashboard/SoundEventsTimeline";
import { SpeakerBehaviourCard } from "@/components/dashboard/SpeakerBehaviourCard";
import { SpeakerTalkTimeChart } from "@/components/dashboard/SpeakerTalkTimeChart";
import { TopicsCard } from "@/components/dashboard/TopicsCard";

type Props = {
  result: JobResult;
  processing?: boolean;
  stage?: string;
};

export function Dashboard({ result, processing, stage }: Props) {
  const intel = result.intelligence;
  const deal = intel?.deal_readiness_score ?? 0;
  const risks = intel?.risk_flags?.length ?? 0;
  const warn = Boolean(result.module_errors?.length);
  const meeting = intel?.meeting_analysis;
  const decision = intel?.decision_recommendation || "unknown";
  const diarization = result.diarization;

  const downloadJson = () => {
    const blob = new Blob([JSON.stringify(result, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${result.job_id}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const downloadTxt = () => {
    const lines = result.transcript.map((u) => `[${formatTime(u.start)}] ${u.speaker}: ${u.text}`);
    const blob = new Blob([lines.join("\n")], { type: "text/plain" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${result.job_id}_transcript.txt`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const copyLink = () => {
    void navigator.clipboard.writeText(window.location.href);
  };

  const printPdf = () => window.print();

  const spk = result.speakers?.length ? result.speakers : ["SPEAKER_00"];

  return (
    <div className="space-y-6">
      {processing ? (
        <GpuStatusCard poll stage={stage} />
      ) : (
        <details className="rounded-[10px] border border-[var(--border)] bg-white p-4">
          <summary className="cursor-pointer text-sm font-medium text-[var(--foreground)]">GPU status</summary>
          <div className="mt-4">
            <GpuStatusCard />
          </div>
        </details>
      )}

      <div className="grid gap-4 md:grid-cols-4">
        <DealReadinessMeter score={deal} />
        <MetricTile title="Duration" value={formatTime(result.duration_seconds)} subtitle="audio length" />
        <MetricTile
          title="Speakers"
          value={String(spk.length)}
          subtitle={`${diarization?.source || "unknown"} · ${Math.round((diarization?.avg_assignment_confidence ?? 0) * 100)}% confidence`}
          highlight={diarization?.needs_review ? "danger" : undefined}
        />
        <MetricTile
          title="Risk flags"
          value={String(risks)}
          subtitle="from intelligence"
          highlight={risks > 0 ? "danger" : undefined}
        />
      </div>

      <div className="grid gap-4 md:grid-cols-3">
        <MetricTile
          title="Dominant speaker"
          value={meeting?.dominant_speaker || "—"}
          subtitle={`share ${meeting?.dominant_share_pct ?? 0}%`}
        />
        <MetricTile
          title="Control shifts"
          value={String(meeting?.control_shift_count ?? 0)}
          subtitle={`gap ${meeting?.dominance_gap_pct ?? 0}%`}
        />
        <MetricTile
          title="Decision"
          value={decision.replace(/_/g, " ")}
          subtitle="business readiness verdict"
          highlight={decision === "do_not_go" ? "danger" : undefined}
        />
      </div>

      <MeetingSummaryCard intel={intel} warn={warn} />
      <div className="grid gap-4 lg:grid-cols-2">
        <ActionItemsCard intel={intel} />
        <RiskFlagsCard intel={intel} />
      </div>
      <KeyMomentsTimeline intel={intel} />

      <div className="grid gap-4 lg:grid-cols-2">
        <EmotionTimelineChart transcript={result.transcript} />
        <EmotionDistributionChart result={{ ...result, speakers: spk }} />
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <SpeakerTalkTimeChart result={{ ...result, speakers: spk }} />
        <SpeakerBehaviourCard result={{ ...result, speakers: spk }} />
      </div>

      <AcousticFeaturesChart result={result} />

      <div className="grid gap-4 lg:grid-cols-2">
        <SilenceAnnotationChart result={result} />
        <SoundEventsTimeline result={result} />
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <TopicsCard result={result} />
        <KeyPhrasesCard result={{ ...result, speakers: spk }} />
      </div>

      <div className="flex flex-wrap gap-3 rounded-[10px] border border-[var(--border)] bg-white p-4 print:hidden">
        <Button type="button" className="rounded-[8px] bg-[var(--primary)]" onClick={downloadJson}>
          Download JSON
        </Button>
        <Button type="button" variant="outline" className="rounded-[8px]" onClick={downloadTxt}>
          Download transcript TXT
        </Button>
        <Button type="button" variant="outline" className="rounded-[8px]" onClick={copyLink}>
          Copy link
        </Button>
        <Button type="button" variant="outline" className="rounded-[8px]" onClick={printPdf}>
          Print / PDF
        </Button>
        {warn ? (
          <Badge variant="warn">
            Modules: {(result.module_errors || []).join(", ")}
          </Badge>
        ) : null}
      </div>
    </div>
  );
}

function MetricTile({
  title,
  value,
  subtitle,
  highlight,
}: {
  title: string;
  value: string;
  subtitle: string;
  highlight?: "danger";
}) {
  return (
    <div
      className={`rounded-[10px] border bg-white p-4 shadow-none ${
        highlight === "danger" ? "border-[var(--danger)]" : "border-[var(--border)]"
      }`}
    >
      <p className="text-xs font-medium uppercase tracking-wide text-[var(--muted)]">{title}</p>
      <p className={`mt-2 text-3xl font-semibold ${highlight === "danger" ? "text-[var(--danger)]" : "text-[var(--primary)]"}`}>
        {value}
      </p>
      <p className="mt-1 text-[11px] text-[var(--muted)]">{subtitle}</p>
    </div>
  );
}
