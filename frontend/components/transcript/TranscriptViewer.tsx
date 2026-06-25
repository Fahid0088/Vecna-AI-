"use client";

import { useEffect } from "react";
import type { UtteranceRow as Ut } from "@/lib/types";
import { ScrollArea } from "@/components/ui/scroll-area";
import { UtteranceRow } from "@/components/transcript/UtteranceRow";

export function TranscriptViewer({ rows }: { rows: Ut[] }) {
  useEffect(() => {
    const fn = (e: Event) => {
      const ce = e as CustomEvent<{ id: number }>;
      const el = document.getElementById(`utterance-${ce.detail.id}`);
      el?.scrollIntoView({ behavior: "smooth", block: "center" });
    };
    window.addEventListener("vecna-seek-utterance", fn as EventListener);
    return () => window.removeEventListener("vecna-seek-utterance", fn as EventListener);
  }, []);

  return (
    <ScrollArea className="h-[calc(100vh-220px)] rounded-[10px] border border-[var(--border)] bg-white p-3">
      <div className="space-y-4 pr-3">
        {rows.map((u) => (
          <UtteranceRow key={u.id} u={u} />
        ))}
      </div>
    </ScrollArea>
  );
}
