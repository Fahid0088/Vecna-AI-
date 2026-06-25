import type { UtteranceRow } from "@/lib/types";

export function SilenceBlock({ utterance }: { utterance: UtteranceRow }) {
  const s = utterance.silence_after;
  if (!s || s.duration_seconds <= 0.05) return null;
  return (
    <div className="my-2 rounded-[8px] bg-[#eef1ef] px-2 py-1 text-[10px] text-[var(--muted)]">
      Silence {s.duration_seconds.toFixed(1)}s · {s.label} ({s.context})
    </div>
  );
}
