import Link from "next/link";
import { Cpu, Mic2, ShieldCheck, Sparkles } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { GpuLandingBadge } from "@/components/layout/GpuLandingBadge";

export default function HomePage() {
  return (
    <div className="space-y-14">
      <section className="rounded-[10px] border border-[var(--border)] bg-white px-8 py-14 shadow-none">
        <div className="mb-4 h-1 w-24 rounded-full bg-[var(--primary)]" />
        <h1 className="text-4xl font-semibold tracking-tight text-[var(--foreground)] md:text-5xl">
          Understand every conversation
        </h1>
        <p className="mt-4 max-w-2xl text-lg text-[var(--muted)]">
          Vecna AI reveals emotions, intent, and behavior hidden in your business meetings — with GPU-accelerated
          understanding tuned for efficient local inference.
        </p>
        <div className="mt-8 flex flex-wrap gap-3">
          <Button asChild className="rounded-[8px] bg-[var(--primary)] hover:bg-[#256845]">
            <Link href="/upload">Upload a recording</Link>
          </Button>
          <Button
            asChild
            variant="outline"
            className="rounded-[8px] border-[var(--border)] bg-white hover:bg-[var(--accent)]"
          >
            <Link href="/upload?mode=mic">Try with microphone</Link>
          </Button>
        </div>
        <div className="mt-6 flex flex-wrap gap-2">
          <GpuLandingBadge />
        </div>
      </section>

      <section className="grid gap-6 rounded-[10px] bg-[var(--accent)] p-8 md:grid-cols-3">
        <Card className="rounded-[10px] border-[var(--border)] bg-white shadow-none">
          <CardContent className="pt-6">
            <Sparkles className="mb-3 h-8 w-8 text-[var(--primary)]" />
            <h3 className="font-semibold text-[var(--foreground)]">Multimodal fusion</h3>
            <p className="mt-2 text-sm text-[var(--muted)]">
              Words, voice tone, silences, and background cues combined into one trustworthy read per utterance.
            </p>
          </CardContent>
        </Card>
        <Card className="rounded-[10px] border-[var(--border)] bg-white shadow-none">
          <CardContent className="pt-6">
            <Mic2 className="mb-3 h-8 w-8 text-[var(--primary)]" />
            <h3 className="font-semibold text-[var(--foreground)]">Meeting-ready pipeline</h3>
            <p className="mt-2 text-sm text-[var(--muted)]">
              Whisper ASR, speaker diarization, intent, entities, topics, and acoustic emotion — orchestrated for 6GB
              VRAM budgets.
            </p>
          </CardContent>
        </Card>
        <Card className="rounded-[10px] border-[var(--border)] bg-white shadow-none">
          <CardContent className="pt-6">
            <ShieldCheck className="mb-3 h-8 w-8 text-[var(--primary)]" />
            <h3 className="font-semibold text-[var(--foreground)]">Private by default</h3>
            <p className="mt-2 text-sm text-[var(--muted)]">
              SQLite jobs, local uploads folder, self-hosted models — no cloud inference required.
            </p>
          </CardContent>
        </Card>
      </section>

      <section className="flex items-center gap-2 text-sm text-[var(--muted)]">
        <Cpu className="h-4 w-4" />
        <span>CUDA path enabled when PyTorch detects your GPU; CPU fallback keeps the app usable everywhere.</span>
      </section>
    </div>
  );
}
