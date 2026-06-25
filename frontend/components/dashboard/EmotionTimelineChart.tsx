"use client";

import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { UtteranceRow } from "@/lib/types";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export function EmotionTimelineChart({ transcript }: { transcript: UtteranceRow[] }) {
  const data = transcript.map((u) => ({
    id: u.id,
    t: (u.start + u.end) / 2,
    joy: u.text_emotion?.joy ?? 0,
    neutral: u.text_emotion?.neutral ?? 0,
    anger: u.text_emotion?.anger ?? 0,
  }));

  return (
    <Card className="h-[360px] rounded-[10px] border-[var(--border)] shadow-none">
      <CardHeader>
        <CardTitle className="text-lg">Emotion over time</CardTitle>
      </CardHeader>
      <CardContent className="h-[260px]">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart
            data={data}
            onClick={(e) => {
              if (!e || !e.activePayload?.[0]) return;
              const row = e.activePayload[0].payload as { id: number };
              window.dispatchEvent(new CustomEvent("vecna-seek-utterance", { detail: { id: row.id } }));
            }}
          >
            <CartesianGrid strokeDasharray="3 3" stroke="#D4E8DC" />
            <XAxis dataKey="t" tickFormatter={(v) => `${Math.floor(v)}s`} />
            <YAxis domain={[0, 1]} />
            <Tooltip />
            <Line type="monotone" dataKey="joy" stroke="#2D7A4F" dot={{ r: 3 }} strokeWidth={2} />
            <Line type="monotone" dataKey="neutral" stroke="#8A9E92" dot={{ r: 2 }} strokeWidth={1.5} />
            <Line type="monotone" dataKey="anger" stroke="#C0392B" dot={{ r: 2 }} strokeWidth={1.5} />
          </LineChart>
        </ResponsiveContainer>
        <p className="mt-2 text-center text-[11px] text-[var(--muted)]">Click a point to scroll the transcript.</p>
      </CardContent>
    </Card>
  );
}
