import type { LucideIcon } from "lucide-react";
import {
  Activity,
  Waves,
  BarChart3,
  CheckCircle2,
  Cpu,
  GitMerge,
  Heart,
  Layers,
  Mic,
  PauseCircle,
  Tag,
  Target,
  TextQuote,
  Users,
  Volume2,
} from "lucide-react";

export type StageDef = {
  label: string;
  icon: LucideIcon;
  gpu?: boolean;
};

export const STAGE_MAP: Record<string, StageDef> = {
  preprocessing: { label: "Cleaning audio...", icon: Waves },
  voice_detection: { label: "Detecting speech regions...", icon: Mic },
  transcribing: { label: "Transcribing with Whisper...", icon: TextQuote, gpu: true },
  identifying_speakers: { label: "Identifying speakers...", icon: Users, gpu: true },
  analyzing_emotions: { label: "Analyzing emotions...", icon: Heart, gpu: true },
  classifying_intents: { label: "Classifying intents...", icon: Target, gpu: true },
  extracting_entities: { label: "Extracting entities...", icon: Tag, gpu: true },
  finding_topics: { label: "Discovering topics...", icon: Layers, gpu: true },
  analyzing_voice: { label: "Analyzing voice tone...", icon: Activity, gpu: true },
  classifying_sounds: { label: "Classifying sounds...", icon: Volume2, gpu: true },
  analyzing_silence: { label: "Interpreting silences...", icon: PauseCircle },
  profiling_behavior: { label: "Profiling behavior...", icon: BarChart3 },
  fusing_signals: { label: "Fusing all signals...", icon: GitMerge },
  generating_insights: { label: "Generating insights...", icon: Cpu },
  finalizing: { label: "Finalizing report...", icon: CheckCircle2 },
  queued: { label: "Queued...", icon: PauseCircle },
  done: { label: "Complete", icon: CheckCircle2 },
};
