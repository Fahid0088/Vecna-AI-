"use client";

import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";
import type { JobResult } from "@/lib/types";
import { colorForEmotion } from "@/lib/utils";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export function SpeakerTalkTimeChart({ result }: { result: JobResult }) {
  const data = result.speakers.map((sp) => ({
    name: sp,
    value: result.speaker_profiles[sp]?.talk_time_pct ?? 0,
  }));

  return (
    <Card className="h-[360px] rounded-[10px] border-[var(--border)] shadow-none">
      <CardHeader>
        <CardTitle className="text-lg">Talk time</CardTitle>
      </CardHeader>
      <CardContent className="h-[260px]">
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie data={data} innerRadius={60} outerRadius={100} paddingAngle={2} dataKey="value" nameKey="name">
              {data.map((_, i) => (
                <Cell key={i} fill={colorForEmotion(["joy", "neutral", "surprise", "fear"][i % 4])} />
              ))}
            </Pie>
            <Tooltip />
          </PieChart>
        </ResponsiveContainer>
      </CardContent>
    </Card>
  );
}
