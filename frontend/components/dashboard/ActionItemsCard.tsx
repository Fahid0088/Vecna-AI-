import type { IntelligenceBlock } from "@/lib/types";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

const urgColor: Record<string, string> = {
  high: "danger",
  medium: "warn",
  low: "default",
} as const;

export function ActionItemsCard({ intel }: { intel: IntelligenceBlock }) {
  return (
    <Card className="rounded-[10px] border-[var(--border)] shadow-none">
      <CardHeader>
        <CardTitle className="text-lg">Action items</CardTitle>
      </CardHeader>
      <CardContent className="space-y-3">
        {intel.action_items?.length ? (
          intel.action_items.map((a, i) => (
            <div key={i} className="rounded-[8px] border border-[var(--border)] bg-[var(--surface)] p-3 text-sm">
              <div className="flex flex-wrap items-center gap-2">
                <span className="font-semibold text-[var(--primary)]">{a.speaker}</span>
                <Badge variant={urgColor[a.urgency] as "danger" | "warn" | "default"}>{a.urgency}</Badge>
              </div>
              <p className="mt-2 text-[var(--foreground)]">{a.item}</p>
            </div>
          ))
        ) : (
          <p className="text-sm text-[var(--muted)]">No structured action items extracted.</p>
        )}
      </CardContent>
    </Card>
  );
}
