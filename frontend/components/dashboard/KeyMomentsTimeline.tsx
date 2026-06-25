import type { IntelligenceBlock } from "@/lib/types";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export function KeyMomentsTimeline({ intel }: { intel: IntelligenceBlock }) {
  return (
    <Card className="rounded-[10px] border-[var(--border)] shadow-none">
      <CardHeader>
        <CardTitle className="text-lg">Key moments</CardTitle>
      </CardHeader>
      <CardContent>
        <div className="flex gap-3 overflow-x-auto pb-2">
          {(intel.key_moments || []).map((k, i) => (
            <div key={i} className="min-w-[220px] rounded-[10px] border border-[var(--border)] bg-[var(--surface)] p-3 text-sm">
              <div className="text-xs font-semibold text-[var(--primary)]">{k.timestamp}</div>
              <div className="mt-1 text-[11px] text-[var(--muted)]">{k.speaker}</div>
              <div className="mt-2 font-medium capitalize text-[var(--foreground)]">{k.type.replace("_", " ")}</div>
              <p className="mt-1 text-[var(--muted)]">{k.note}</p>
            </div>
          ))}
          {!intel.key_moments?.length ? <p className="text-[var(--muted)]">No key moments listed.</p> : null}
        </div>
      </CardContent>
    </Card>
  );
}
