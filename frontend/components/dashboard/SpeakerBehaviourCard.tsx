"use client";

import {
  PolarAngleAxis,
  PolarGrid,
  Radar,
  RadarChart,
  ResponsiveContainer,
  Tooltip,
} from "recharts";
import type { JobResult } from "@/lib/types";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export function SpeakerBehaviourCard({ result }: { result: JobResult }) {
  return (
    <Card className="min-h-[380px] rounded-[10px] border-[var(--border)] shadow-none">
      <CardHeader>
        <CardTitle className="text-lg">Speaker behaviour</CardTitle>
      </CardHeader>
      <CardContent>
        <Tabs defaultValue={result.speakers[0]}>
          <TabsList className="flex flex-wrap">
            {result.speakers.map((sp) => (
              <TabsTrigger key={sp} value={sp}>
                {sp}
              </TabsTrigger>
            ))}
          </TabsList>
          {result.speakers.map((sp) => {
            const p = result.speaker_profiles[sp];
            const radar = [
              { m: "Trust", v: p?.trust_score ?? 0 },
              { m: "Engage", v: p?.engagement_score ?? 0 },
              { m: "Commit", v: (p?.commitment_score ?? 0) * 100 },
              { m: "Formal", v: (p?.formality_score ?? 0) * 100 },
              { m: "Hedge", v: (p?.hedging_score ?? 0) * 100 },
            ];
            return (
              <TabsContent key={sp} value={sp}>
                <div className="grid gap-4 md:grid-cols-2">
                  <div className="h-64">
                    <ResponsiveContainer width="100%" height="100%">
                      <RadarChart data={radar}>
                        <PolarGrid stroke="#D4E8DC" />
                        <PolarAngleAxis dataKey="m" tick={{ fill: "#5A6A62", fontSize: 11 }} />
                        <Tooltip />
                        <Radar dataKey="v" stroke="#2D7A4F" fill="#2D7A4F" fillOpacity={0.35} />
                      </RadarChart>
                    </ResponsiveContainer>
                  </div>
                  <div className="space-y-3 text-sm">
                    <Metric label="Turns" value={String(p?.turn_count ?? 0)} />
                    <Metric label="Interruptions" value={String(p?.interruption_count ?? 0)} />
                    <Metric label="Dominant emotion" value={p?.dominant_emotion || "—"} />
                    <div className="flex flex-wrap gap-1 pt-2">
                      {(p?.behaviour_tags || []).map((t) => (
                        <span key={t} className="rounded-[8px] bg-[var(--accent)] px-2 py-0.5 text-xs text-[var(--primary)]">
                          {t}
                        </span>
                      ))}
                    </div>
                  </div>
                </div>
              </TabsContent>
            );
          })}
        </Tabs>
      </CardContent>
    </Card>
  );
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex justify-between border-b border-[var(--border)] py-1">
      <span className="text-[var(--muted)]">{label}</span>
      <span className="font-medium text-[var(--foreground)]">{value}</span>
    </div>
  );
}
