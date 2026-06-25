"use client";

import { colorForEmotion } from "@/lib/utils";

export function EmotionBadge({ emotion }: { emotion: string }) {
  const c = colorForEmotion(emotion);
  return (
    <span
      className="rounded-[8px] px-2 py-0.5 text-[11px] font-medium capitalize"
      style={{ backgroundColor: `${c}22`, color: c }}
    >
      {emotion}
    </span>
  );
}
