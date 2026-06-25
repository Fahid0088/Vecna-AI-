import type { IntelligenceBlock } from "@/lib/types";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export function RiskFlagsCard({ intel }: { intel: IntelligenceBlock }) {
  return (
    <Card className="rounded-[10px] border-[var(--border)] shadow-none">
      <CardHeader>
        <CardTitle className="text-lg text-[var(--danger)]">Risk flags</CardTitle>
      </CardHeader>
      <CardContent>
        <ul className="list-disc space-y-2 pl-5 text-sm text-[var(--foreground)]">
          {(intel.risk_flags || []).map((r, i) => (
            <li key={i}>{r}</li>
          ))}
          {!intel.risk_flags?.length ? <li className="list-none pl-0 text-[var(--muted)]">None highlighted.</li> : null}
        </ul>
      </CardContent>
    </Card>
  );
}
