import type { JobResult } from "@/lib/types";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export function SoundEventsTimeline({ result }: { result: JobResult }) {
  const ev = result.sound_events || [];
  return (
    <Card className="rounded-[10px] border-[var(--border)] shadow-none">
      <CardHeader>
        <CardTitle className="text-lg">Background sounds</CardTitle>
      </CardHeader>
      <CardContent className="max-h-72 space-y-3 overflow-y-auto text-sm">
        {ev.length ? (
          ev.map((s, i) => (
            <div key={i} className="rounded-[8px] border border-[var(--border)] bg-[var(--surface)] p-3">
              <div className="flex justify-between font-medium text-[var(--foreground)]">
                <span>{s.label}</span>
                <span className="text-[var(--muted)]">{s.timestamp.toFixed(1)}s</span>
              </div>
              <div className="mt-2 h-2 rounded-full bg-[var(--accent)]">
                <div
                  className="h-2 rounded-full bg-[var(--primary)]"
                  style={{ width: `${Math.min(100, s.confidence * 100)}%` }}
                />
              </div>
            </div>
          ))
        ) : (
          <p className="text-[var(--muted)]">No prominent background events detected.</p>
        )}
      </CardContent>
    </Card>
  );
}
