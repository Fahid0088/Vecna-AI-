import { AlertTriangle } from "lucide-react";

export function CredibilityFlag({ active, detail }: { active: boolean; detail?: string }) {
  if (!active) return null;
  return (
    <div className="mt-1 flex items-center gap-1 text-[11px] font-medium text-[var(--danger)]">
      <AlertTriangle className="h-3.5 w-3.5" />
      {detail || "Credibility gap"}
    </div>
  );
}
