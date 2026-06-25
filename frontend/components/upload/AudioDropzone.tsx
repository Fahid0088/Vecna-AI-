"use client";

import { useCallback, useState } from "react";
import { useDropzone } from "react-dropzone";
import { Upload } from "lucide-react";

import { uploadAudio } from "@/lib/api";
import { Button } from "@/components/ui/button";

const MAX = 500 * 1024 * 1024;

type Props = {
  onJobCreated: (jobId: string) => void;
};

export function AudioDropzone({ onJobCreated }: Props) {
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  const onDrop = useCallback(
    async (files: File[]) => {
      const f = files[0];
      if (!f) return;
      if (f.size > MAX) {
        setErr("File exceeds 500MB limit.");
        return;
      }
      setErr(null);
      setBusy(true);
      try {
        const r = await uploadAudio(f);
        onJobCreated(r.job_id);
      } catch {
        setErr("Upload failed — is the backend running on port 8000?");
      } finally {
        setBusy(false);
      }
    },
    [onJobCreated]
  );

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { "audio/*": [".wav", ".mp3", ".m4a", ".ogg", ".webm"] },
    maxFiles: 1,
    disabled: busy,
  });

  return (
    <div
      {...getRootProps()}
      className={`flex cursor-pointer flex-col items-center justify-center rounded-[10px] border-2 border-dashed border-[var(--border)] bg-[var(--accent)] px-6 py-14 transition-colors hover:bg-[#dff5ea] ${
        isDragActive ? "border-[var(--primary)]" : ""
      }`}
    >
      <input {...getInputProps()} />
      <Upload className="mb-3 h-10 w-10 text-[var(--primary)]" />
      <p className="text-center text-sm font-medium text-[var(--foreground)]">
        Drag & drop audio, or click to browse
      </p>
      <p className="mt-1 text-center text-xs text-[var(--muted)]">WAV, MP3, M4A, OGG, WEBM — max 500MB</p>
      <Button type="button" className="mt-6 rounded-[8px] bg-[var(--primary)]" disabled={busy}>
        {busy ? "Uploading…" : "Select file"}
      </Button>
      {err ? <p className="mt-4 text-sm text-[var(--danger)]">{err}</p> : null}
    </div>
  );
}
