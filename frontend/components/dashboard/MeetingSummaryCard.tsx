import type { IntelligenceBlock } from "@/lib/types";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export function MeetingSummaryCard({
  intel,
  warn,
}: {
  intel: IntelligenceBlock;
  warn?: boolean;
}) {
  return (
    <Card className="rounded-[10px] border-[var(--border)] shadow-none">
      <CardHeader className="flex flex-row items-center justify-between">
        <CardTitle className="text-lg">Meeting intelligence</CardTitle>
        {warn ? (
          <Badge variant="warn">
            Partial
          </Badge>
        ) : null}
      </CardHeader>
      <CardContent className="space-y-3 text-sm leading-relaxed text-[var(--foreground)]">
        <p>{intel.summary}</p>
      </CardContent>
    </Card>
  );
}
