"use client";

import {
  Area,
  CartesianGrid,
  ComposedChart,
  Legend,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { JobResult } from "@/lib/types";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export function AcousticFeaturesChart({ result }: { result: JobResult }) {
  const data = result.acoustic_timeline || [];

  return (
    <Card className="h-[420px] rounded-[10px] border-[var(--border)] shadow-none">
      <CardHeader>
        <CardTitle className="text-lg">Acoustic features</CardTitle>
      </CardHeader>
      <CardContent className="h-[320px]">
        <ResponsiveContainer width="100%" height="100%">
          <ComposedChart data={data}>
            <CartesianGrid strokeDasharray="3 3" stroke="#D4E8DC" />
            <XAxis dataKey="time" tickFormatter={(v) => `${v}s`} />
            <YAxis yAxisId="p" orientation="left" />
            <YAxis yAxisId="e" orientation="right" />
            <Tooltip />
            <Legend />
            <Area yAxisId="e" type="monotone" dataKey="energy" fill="#E8F5EE" stroke="#2D7A4F" />
            <Line yAxisId="p" type="monotone" dataKey="pitch" stroke="#5B8DB8" dot={false} strokeWidth={2} />
          </ComposedChart>
        </ResponsiveContainer>
      </CardContent>
    </Card>
  );
}
