"use client";

import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { JobResult } from "@/lib/types";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export function EmotionDistributionChart({ result }: { result: JobResult }) {
  const cats = ["joy", "neutral", "anger", "fear", "sadness"];
  const rows = result.speakers.map((sp) => {
    const row: Record<string, number | string> = { speaker: sp };
    for (const c of cats) row[c] = 0;
    for (const u of result.transcript) {
      if (u.speaker !== sp) continue;
      const d = u.fused_emotion.dominant;
      if (d in row) row[d] = (row[d] as number) + 1;
    }
    return row;
  });

  return (
    <Card className="h-[360px] rounded-[10px] border-[var(--border)] shadow-none">
      <CardHeader>
        <CardTitle className="text-lg">Emotion by speaker</CardTitle>
      </CardHeader>
      <CardContent className="h-[260px]">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={rows}>
            <CartesianGrid strokeDasharray="3 3" stroke="#D4E8DC" />
            <XAxis dataKey="speaker" />
            <YAxis allowDecimals={false} />
            <Tooltip />
            <Legend />
            {cats.map((c, i) => (
              <Bar key={c} dataKey={c} stackId="a" fill={["#2D7A4F", "#8A9E92", "#C0392B", "#B87A00", "#5B8DB8"][i]} />
            ))}
          </BarChart>
        </ResponsiveContainer>
      </CardContent>
    </Card>
  );
}
