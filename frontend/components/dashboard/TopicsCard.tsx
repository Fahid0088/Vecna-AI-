import type { JobResult } from "@/lib/types";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export function TopicsCard({ result }: { result: JobResult }) {
  const topics = result.topics || [];
  const max = Math.max(...topics.map((t) => t.utterance_count), 1);

  return (
    <Card className="rounded-[10px] border-[var(--border)] shadow-none">
      <CardHeader>
        <CardTitle className="text-lg">Topics</CardTitle>
      </CardHeader>
      <CardContent className="flex min-h-[220px] flex-wrap items-center justify-center gap-4">
        {topics.length ? (
          topics.map((t) => {
            const size = 64 + (t.utterance_count / max) * 72;
            return (
              <div
                key={t.topic_id}
                className="flex flex-col items-center justify-center rounded-full bg-[var(--accent)] text-center font-medium text-[var(--primary)] shadow-none"
                style={{ width: size, height: size, fontSize: 12 }}
              >
                <span className="px-2 leading-tight">{t.label}</span>
                <span className="text-[10px] text-[var(--muted)]">{t.utterance_count}</span>
              </div>
            );
          })
        ) : (
          <p className="text-sm text-[var(--muted)]">Not enough utterances for stable topic clustering.</p>
        )}
      </CardContent>
    </Card>
  );
}
