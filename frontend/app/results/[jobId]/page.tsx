"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import type { JobApiResponse, JobResult } from "@/lib/types";
import { fetchJob } from "@/lib/api";
import { Dashboard } from "@/components/dashboard/Dashboard";
import { TranscriptViewer } from "@/components/transcript/TranscriptViewer";
import { UploadProgress } from "@/components/upload/UploadProgress";

function skeletonResult(jobId: string): JobResult {
  return {
    job_id: jobId,
    filename: "",
    duration_seconds: 0,
    processing_time_seconds: 0,
    gpu_used: false,
    speakers: ["SPEAKER_00"],
    transcript: [],
    sound_events: [],
    speaker_profiles: {},
    diarization: {
      source: "pending",
      speaker_count: 0,
      speakers: [],
      segment_count: 0,
      utterance_count: 0,
      avg_assignment_confidence: 0,
      low_confidence_utterance_count: 0,
      needs_review: false,
    },
    intelligence: {
      summary: "",
      action_items: [],
      deal_readiness_score: 0,
      risk_flags: [],
      key_moments: [],
      decision_recommendation: "",
      meeting_analysis: {
        dominant_speaker: "SPEAKER_00",
        dominant_share_pct: 0,
        runner_up_share_pct: 0,
        dominance_gap_pct: 0,
        control_shift_count: 0,
        control_shifts: [],
        speaker_rankings: [],
      },
    },
    topics: [],
    acoustic_timeline: [],
    silence_summary: { total_silence_seconds: 0, silence_pct: 0, notable_silences: [] },
    gpu_stats: { device: "", cuda_version: "", peak_vram_gb: 0, total_processing_seconds: 0 },
  };
}

export default function ResultsPage() {
  const params = useParams<{ jobId: string }>();
  const jobId = params.jobId;
  const [job, setJob] = useState<JobApiResponse | null>(null);

  useEffect(() => {
    let cancelled = false;
    const tick = async () => {
      try {
        const j = await fetchJob(jobId);
        if (!cancelled) setJob(j);
      } catch {
        if (!cancelled) setJob(null);
      }
    };
    tick();
    const id = setInterval(tick, 3000);
    return () => {
      cancelled = true;
      clearInterval(id);
    };
  }, [jobId]);

  if (!job) {
    return <p className="text-[var(--muted)]">Loading job…</p>;
  }

  const processing = job.status !== "done" && job.status !== "error";
  const result = job.result || skeletonResult(jobId);

  if (job.status === "error") {
    return (
      <div className="rounded-[10px] border border-[var(--danger)] bg-[#FDECEA] p-6 text-[var(--danger)]">
        <p className="font-semibold">Job failed</p>
        <p className="mt-2 text-sm">{job.error}</p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-[var(--foreground)]">Analysis results</h1>
        <p className="text-sm text-[var(--muted)]">
          Job <span className="font-mono">{jobId}</span> · {job.filename}
        </p>
      </div>

      {processing ? (
        <UploadProgress stage={job.stage || "queued"} status={job.status} />
      ) : null}

      <div className="space-y-6">
        <Dashboard result={result} processing={processing} stage={job.stage} />

        <section className="space-y-3">
          <h2 className="text-xl font-semibold text-[var(--foreground)]">Transcript</h2>
          {processing && !job.result ? (
            <p className="rounded-[10px] border border-[var(--border)] bg-white p-6 text-sm text-[var(--muted)]">
              Transcript will appear here when processing completes.
            </p>
          ) : (
            <TranscriptViewer rows={result.transcript} />
          )}
        </section>
      </div>
    </div>
  );
}
