"use client";

import { useEffect, useRef, useState } from "react";
import { Mic, Square } from "lucide-react";

import { uploadAudio, websocketStreamUrl } from "@/lib/api";
import { Button } from "@/components/ui/button";

type Props = {
  onJobCreated: (jobId: string) => void;
};

export function MicRecorder({ onJobCreated }: Props) {
  const [recording, setRecording] = useState(false);
  const [liveStatus, setLiveStatus] = useState<string>("Idle");
  const [err, setErr] = useState<string | null>(null);
  const mediaRecorder = useRef<MediaRecorder | null>(null);
  const chunks = useRef<Blob[]>([]);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const audioCtx = useRef<AudioContext | null>(null);
  const analyser = useRef<AnalyserNode | null>(null);
  const wsRef = useRef<WebSocket | null>(null);
  const sessionId = useRef<string | null>(null);
  const raf = useRef<number>();

  useEffect(() => {
    return () => {
      if (raf.current) cancelAnimationFrame(raf.current);
      audioCtx.current?.close();
      wsRef.current?.close();
    };
  }, []);

  const drawWave = () => {
    const canvas = canvasRef.current;
    const an = analyser.current;
    if (!canvas || !an) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    const data = new Uint8Array(an.frequencyBinCount);
    const loop = () => {
      an.getByteTimeDomainData(data);
      ctx.fillStyle = "#E8F5EE";
      ctx.fillRect(0, 0, canvas.width, canvas.height);
      ctx.strokeStyle = "#2D7A4F";
      ctx.lineWidth = 2;
      ctx.beginPath();
      const slice = canvas.width / data.length;
      let x = 0;
      for (let i = 0; i < data.length; i++) {
        const v = data[i] / 128.0;
        const y = (v * canvas.height) / 2;
        if (i === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
        x += slice;
      }
      ctx.stroke();
      raf.current = requestAnimationFrame(loop);
    };
    loop();
  };

  const start = async () => {
    setErr(null);
    chunks.current = [];
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      audioCtx.current = new AudioContext();
      const source = audioCtx.current.createMediaStreamSource(stream);
      analyser.current = audioCtx.current.createAnalyser();
      analyser.current.fftSize = 2048;
      source.connect(analyser.current);
      drawWave();

      try {
        let attempts = 0;
        const maxAttempts = 4;
        const connect = () => {
          attempts += 1;
          const ws = new WebSocket(websocketStreamUrl());
          wsRef.current = ws;
          ws.binaryType = "arraybuffer";
          ws.onopen = () => {
            ws.send(
              JSON.stringify({
                type: "start",
                filename: "live-recording.webm",
                mimeType: "audio/webm",
              })
            );
            setLiveStatus("Connected");
            reconnectAttempts = 0;
          };
          ws.onmessage = (event) => {
            try {
              const payload = JSON.parse(event.data);
              if (payload.session_id) sessionId.current = payload.session_id;
              if (payload.type === "ready") setLiveStatus("Ready to stream");
              if (payload.type === "live_started") setLiveStatus(`Streaming ${payload.filename}`);
              if (payload.type === "chunk_ack") setLiveStatus(`Streaming… ${Math.round((payload.buffered_bytes || 0) / 1024)} KB buffered`);
              if (payload.type === "job_created") {
                setLiveStatus("Analysis started");
                onJobCreated(payload.job_id);
              }
              if (payload.type === "live_error") setErr(payload.message || "Live stream error");
            } catch {
              /* ignore non-JSON messages */
            }
          };
          ws.onerror = () => setErr("Live stream connection failed.");
          ws.onclose = () => {
            if (recording && attempts < maxAttempts) {
              setLiveStatus("Reconnecting…");
              setTimeout(connect, attempts * 1000 + 500);
            } else if (recording) {
              setLiveStatus("Live stream unavailable");
            }
          };
        };

        // reconnectAttempts kept outside lifecycle
        let reconnectAttempts = 0;
        connect();
      } catch {
        setLiveStatus("Live stream unavailable");
      }

      const mr = new MediaRecorder(stream, { mimeType: "audio/webm" });
      mediaRecorder.current = mr;
      mr.ondataavailable = (e) => {
        if (e.data.size > 0) chunks.current.push(e.data);
        try {
          wsRef.current?.send(e.data);
        } catch {
          /* ignore */
        }
      };
      mr.start(250);
      setRecording(true);
      setLiveStatus("Recording live");
    } catch {
      setErr("Microphone permission denied or unavailable.");
    }
  };

  const stop = async () => {
    setRecording(false);
    setLiveStatus("Finalizing");
    if (raf.current) cancelAnimationFrame(raf.current);
    mediaRecorder.current?.stop();
    mediaRecorder.current?.stream.getTracks().forEach((t) => t.stop());
    try {
      wsRef.current?.send(JSON.stringify({ type: "stop", session_id: sessionId.current }));
      await new Promise((r) => setTimeout(r, 700));
      wsRef.current?.close();
      if (!sessionId.current) {
        const blob = new Blob(chunks.current, { type: "audio/webm" });
        const file = new File([blob], "recording.webm", { type: "audio/webm" });
        const res = await uploadAudio(file);
        onJobCreated(res.job_id);
      }
    } catch {
      setErr("Upload failed after recording.");
    }
  };

  return (
    <div className="space-y-4 rounded-[10px] border border-[var(--border)] bg-white p-6">
      <canvas ref={canvasRef} width={640} height={120} className="w-full max-w-full rounded-[8px] bg-[var(--accent)]" />
      <div className="flex gap-3">
        {!recording ? (
          <Button type="button" className="rounded-[8px] bg-[var(--primary)]" onClick={start}>
            <Mic className="mr-2 h-4 w-4" /> Start recording
          </Button>
        ) : (
          <Button type="button" variant="outline" className="rounded-[8px]" onClick={stop}>
            <Square className="mr-2 h-4 w-4" /> Stop & upload
          </Button>
        )}
      </div>
      <div className="flex flex-wrap items-center gap-2 text-xs text-[var(--muted)]">
        <span>Live status: {liveStatus}</span>
        {sessionId.current ? <span>Session {sessionId.current.slice(0, 8)}</span> : null}
      </div>
      {err ? <p className="text-sm text-[var(--danger)]">{err}</p> : null}
      <p className="text-xs text-[var(--muted)]">
        Live microphone chunks stream to the backend websocket. When you stop, the backend creates the analysis job immediately.
      </p>
    </div>
  );
}
