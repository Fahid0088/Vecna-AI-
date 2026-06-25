"use client";

import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { JobResult } from "@/lib/types";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export function KeyPhrasesCard({ result }: { result: JobResult }) {
  const ks = result.keyword_scores_by_speaker || {};

  return (
    <Card className="min-h-[380px] rounded-[10px] border-[var(--border)] shadow-none">
      <CardHeader>
        <CardTitle className="text-lg">Key phrases</CardTitle>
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
            const rows = (ks[sp] || []).map((x) => ({ phrase: x.phrase.slice(0, 24), score: x.score }));
            return (
              <TabsContent key={sp} value={sp}>
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={rows} layout="vertical">
                      <CartesianGrid strokeDasharray="3 3" stroke="#D4E8DC" />
                      <XAxis type="number" />
                      <YAxis type="category" dataKey="phrase" width={120} tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Bar dataKey="score" fill="#2D7A4F" radius={[0, 8, 8, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </TabsContent>
            );
          })}
        </Tabs>
      </CardContent>
    </Card>
  );
}
