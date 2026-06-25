import { Suspense } from "react";
import { UploadPageClient } from "./UploadPageClient";

export default function UploadPage() {
  return (
    <Suspense fallback={<p className="text-[var(--muted)]">Loading…</p>}>
      <UploadPageClient />
    </Suspense>
  );
}
