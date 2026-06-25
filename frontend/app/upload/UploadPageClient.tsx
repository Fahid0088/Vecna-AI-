"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { AudioDropzone } from "@/components/upload/AudioDropzone";
import { MicRecorder } from "@/components/upload/MicRecorder";

export function UploadPageClient() {
  const router = useRouter();
  const sp = useSearchParams();
  const mode = sp.get("mode");

  const go = (jobId: string) => router.push(`/results/${jobId}`);

  return (
    <div className="mx-auto max-w-3xl space-y-8">
      <div>
        <h1 className="text-3xl font-semibold text-[var(--foreground)]">Analyze audio</h1>
        <p className="mt-2 text-[var(--muted)]">Upload a meeting recording or capture from your microphone.</p>
      </div>
      <Tabs defaultValue={mode === "mic" ? "mic" : "file"} className="w-full">
        <TabsList className="w-full justify-start">
          <TabsTrigger value="file">Upload file</TabsTrigger>
          <TabsTrigger value="mic">Use microphone</TabsTrigger>
        </TabsList>
        <TabsContent value="file">
          <AudioDropzone onJobCreated={go} />
        </TabsContent>
        <TabsContent value="mic">
          <MicRecorder onJobCreated={go} />
        </TabsContent>
      </Tabs>
    </div>
  );
}
