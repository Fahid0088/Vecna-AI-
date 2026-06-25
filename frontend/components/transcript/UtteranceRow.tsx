import type { UtteranceRow as Ut } from "@/lib/types";
import { formatTime } from "@/lib/utils";
import { CredibilityFlag } from "@/components/transcript/CredibilityFlag";
import { EmotionBadge } from "@/components/transcript/EmotionBadge";
import { EntityHighlight } from "@/components/transcript/EntityHighlight";
import { IntentBadge } from "@/components/transcript/IntentBadge";
import { SilenceBlock } from "@/components/transcript/SilenceBlock";

export function UtteranceRow({ u }: { u: Ut }) {
  return (
    <article id={`utterance-${u.id}`} className="scroll-mt-24 rounded-[10px] border border-[var(--border)] bg-white p-4">
      <div className="flex flex-wrap items-center gap-2 text-xs text-[var(--muted)]">
        <span className="font-semibold text-[var(--primary)]">{u.speaker}</span>
        <span>
          {formatTime(u.start)} – {formatTime(u.end)}
        </span>
        <EmotionBadge emotion={u.fused_emotion.dominant} />
        <IntentBadge intent={u.intent} score={u.intent_score} />
      </div>
      <p className="mt-2 text-sm leading-relaxed text-[var(--foreground)]">{u.text}</p>
      <EntityHighlight utterance={u} />
      <CredibilityFlag active={u.fused_emotion.credibility_gap} detail={u.fused_emotion.credibility_gap_detail} />
      {u.keywords?.length ? (
        <div className="mt-2 flex flex-wrap gap-1 text-[10px] text-[var(--muted)]">
          {u.keywords.map((k) => (
            <span key={k} className="rounded-[6px] bg-[var(--accent)] px-1.5 py-0.5">
              {k}
            </span>
          ))}
        </div>
      ) : null}
      <SilenceBlock utterance={u} />
    </article>
  );
}
