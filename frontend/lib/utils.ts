import { type ClassValue, clsx } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatTime(seconds: number): string {
  const s = Math.max(0, Math.floor(seconds));
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  const sec = s % 60;
  return `${String(h).padStart(2, "0")}:${String(m).padStart(2, "0")}:${String(sec).padStart(2, "0")}`;
}

export function colorForEmotion(emotion: string): string {
  const e = emotion.toLowerCase();
  const map: Record<string, string> = {
    joy: "#2D7A4F",
    happy: "#2D7A4F",
    neutral: "#8A9E92",
    anger: "#C0392B",
    fear: "#B87A00",
    sadness: "#5B8DB8",
    surprise: "#7B5EA7",
    disgust: "#8B6355",
  };
  return map[e] || "#8A9E92";
}
