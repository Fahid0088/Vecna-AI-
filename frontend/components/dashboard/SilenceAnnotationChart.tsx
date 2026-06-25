"use client";

import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { JobResult } from "@/lib/types";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

const COLORS: Record<string, string> = {
  negotiation_pressure: "#C0392B",
  thoughtful_pause: "#B87A00",
  long_pause: "#8B6355",
  normal: "#8A9E92",
};

export function SilenceAnnotationChart({ result }: { result: JobResult }) {
  const data = (result.silence_summary?.notable_silences || []).map((s, i) => ({
    ...s,
    idx: `${Math.round(s.start)}s`,
    fill: COLORS[s.label] || "#8A9E92",
    key: i,
  }));

  return (
    <Card className="h-[360px] rounded-[10px] border-[var(--border)] shadow-none">
      <CardHeader>
        <CardTitle className="text-lg">Silence gaps</CardTitle>
      </CardHeader>
      <CardContent className="h-[260px]">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={data}>
            <CartesianGrid strokeDasharray="3 3" stroke="#D4E8DC" />
            <XAxis dataKey="idx" />
            <YAxis />
            <Tooltip />
            <Bar dataKey="duration" name="seconds">
              {data.map((e, i) => (
                <Cell key={i} fill={e.fill} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </CardContent>
    </Card>
  );
}
