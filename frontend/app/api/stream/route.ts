import { NextResponse } from "next/server";

import { websocketStreamUrl } from "@/lib/api";

/**
 * Next.js App Router does not expose raw WebSocket upgrades on this route.
 * Clients should connect to the backend URL returned here (same origin as FastAPI).
 */
export async function GET() {
  return NextResponse.json({
    mode: "websocket",
    url: websocketStreamUrl(),
    hint: "Open a WebSocket to `url` for live chunks; processing still uses POST /upload.",
  });
}
