const BACKEND = (process.env.NEXT_PUBLIC_BACKEND_URL || "http://localhost:8000").replace(/\/+$/, "");

export async function GET(
  _req: Request,
  { params }: { params: { jobId: string } }
) {
  const res = await fetch(`${BACKEND}/job/${params.jobId}`, { cache: "no-store" });
  const text = await res.text();
  return new Response(text, {
    status: res.status,
    headers: { "Content-Type": "application/json" },
  });
}
