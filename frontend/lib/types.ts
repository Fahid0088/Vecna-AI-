export type GpuStatus = {
  cuda_available: boolean;
  gpu_name: string;
  vram_total_gb: number;
  vram_used_gb: number;
  vram_free_gb: number;
  vram_reserved_gb?: number;
  cuda_version?: string;
  pytorch_version?: string;
};

export type JobApiResponse = {
  id: string;
  status: string;
  stage: string;
  filename?: string | null;
  error?: string | null;
  result?: JobResult | null;
  processing_time_seconds?: number | null;
  gpu_used?: number;
  audio_duration_seconds?: number | null;
};

export type UtteranceRow = {
  id: number;
  speaker: string;
  speaker_confidence?: number;
  start: number;
  end: number;
  text: string;
  entities: { text: string; label: string }[];
  intent: string;
  intent_score: number;
  keywords: string[];
  text_emotion: Record<string, number>;
  acoustic_emotion: { dominant: string; score: number };
  prosody: {
    mean_pitch_hz: number;
    rms_energy: number;
    speech_rate_wps: number;
    formant_f1_hz?: number;
    formant_f2_hz?: number;
    jitter_local?: number;
    shimmer_local?: number;
  };
  fused_emotion: {
    dominant: string;
    scores: Record<string, number>;
    credibility_gap: boolean;
    credibility_gap_detail: string;
  };
  silence_after: { duration_seconds: number; label: string; context: string };
};

export type JobResult = {
  job_id: string;
  filename: string;
  duration_seconds: number;
  processing_time_seconds: number;
  gpu_used: boolean;
  speakers: string[];
  transcript: UtteranceRow[];
  sound_events: { timestamp: number; label: string; confidence: number }[];
  speaker_profiles: Record<string, SpeakerProfile>;
  diarization?: DiarizationBlock;
  intelligence: IntelligenceBlock;
  topics: TopicBlock[];
  keyword_scores_by_speaker?: Record<string, { phrase: string; score: number }[]>;
  acoustic_timeline: AcousticPoint[];
  silence_summary: SilenceSummary;
  gpu_stats: GpuStatsBlock;
  module_errors?: string[];
  warning?: string;
};

export type SpeakerProfile = {
  talk_time_seconds: number;
  talk_time_pct: number;
  turn_count: number;
  interruption_count: number;
  question_count: number;
  avg_response_time_seconds: number;
  dominant_emotion: string;
  hedging_score: number;
  commitment_score: number;
  formality_score: number;
  persuasion_tactics: string[];
  deception_signals: string[];
  behaviour_tags: string[];
  trust_score: number;
  engagement_score: number;
};

export type DiarizationBlock = {
  source: string;
  speaker_count: number;
  speakers: string[];
  segment_count: number;
  utterance_count: number;
  avg_assignment_confidence: number;
  low_confidence_utterance_count: number;
  needs_review: boolean;
};

export type IntelligenceBlock = {
  summary: string;
  action_items: { speaker: string; item: string; urgency: string }[];
  deal_readiness_score: number;
  risk_flags: string[];
  key_moments: { timestamp: string; speaker: string; type: string; note: string }[];
  decision_recommendation?: string;
  meeting_analysis?: MeetingAnalysisBlock;
};

export type MeetingAnalysisBlock = {
  dominant_speaker: string;
  dominant_share_pct: number;
  runner_up_share_pct: number;
  dominance_gap_pct: number;
  control_shift_count: number;
  control_shifts: { index: number; speaker: string; start: number; from: string }[];
  speaker_rankings: { speaker: string; talk_time_pct: number; turn_count: number; interruption_count: number }[];
};

export type TopicBlock = {
  topic_id: number;
  label: string;
  utterance_count: number;
  keywords: string[];
};

export type AcousticPoint = {
  time: number;
  speaker: string;
  pitch: number;
  energy: number;
  speech_rate: number;
  formant_f1_hz?: number;
  formant_f2_hz?: number;
};

export type SilenceSummary = {
  total_silence_seconds: number;
  silence_pct: number;
  notable_silences: { start: number; duration: number; label: string }[];
};

export type GpuStatsBlock = {
  device: string;
  cuda_version: string;
  peak_vram_gb: number;
  total_processing_seconds: number;
};
