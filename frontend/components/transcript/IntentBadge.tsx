export function IntentBadge({ intent, score }: { intent: string; score: number }) {
  return (
    <span className="rounded-[8px] bg-[var(--accent)] px-2 py-0.5 text-[11px] font-medium text-[var(--primary)]">
      {intent} · {(score * 100).toFixed(0)}%
    </span>
  );
}
