"use client";

import { Cell, Pie, PieChart, ResponsiveContainer } from "recharts";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export function DealReadinessMeter({ score }: { score: number }) {
  const rest = Math.max(0, 100 - score);
  const data = [
    { name: "score", value: score },
    { name: "rest", value: rest },
  ];

  return (
    <Card className="rounded-[10px] border-[var(--border)] shadow-none">
      <CardHeader className="pb-0">
        <CardTitle className="text-lg">Deal readiness</CardTitle>
      </CardHeader>
      <CardContent className="flex flex-col items-center pb-4 pt-0">
        <div className="h-44 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie
                data={data}
                dataKey="value"
                startAngle={180}
                endAngle={0}
                innerRadius={52}
                outerRadius={70}
                stroke="none"
              >
                <Cell fill="#2D7A4F" />
                <Cell fill="#E8F5EE" />
              </Pie>
            </PieChart>
          </ResponsiveContainer>
        </div>
        <div className="-mt-16 text-3xl font-semibold text-[var(--primary)]">{score}</div>
        <p className="text-xs text-[var(--muted)]">Weighted outlook from intents & fusion signals</p>
      </CardContent>
    </Card>
  );
}
