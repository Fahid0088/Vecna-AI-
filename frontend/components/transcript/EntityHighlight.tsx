import type { UtteranceRow } from "@/lib/types";

/** Render text with simple entity chips below — inline spans optional extension */
export function EntityHighlight({ utterance }: { utterance: UtteranceRow }) {
  if (!utterance.entities?.length) return null;
  return (
    <div className="mt-1 flex flex-wrap gap-1">
      {utterance.entities.map((e, i) => (
        <span key={`${e.text}-${i}`} className="rounded-[6px] bg-[#f0f4f2] px-1.5 py-0.5 text-[10px] text-[var(--muted)]">
          <span className="font-semibold text-[var(--foreground)]">{e.text}</span> · {e.label}
        </span>
      ))}
    </div>
  );
}
