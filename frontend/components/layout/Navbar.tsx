import Link from "next/link";

export function Navbar() {
  return (
    <header className="sticky top-0 z-40 border-b border-[var(--border)] bg-white/95 backdrop-blur">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-4">
        <Link href="/" className="flex items-center gap-2 text-lg font-semibold text-[var(--primary)]">
          <span className="inline-block h-8 w-8 rounded-[8px] bg-[var(--accent)] text-center leading-8 text-[var(--primary)]">
            V
          </span>
          Vecna AI
        </Link>
        <nav className="flex gap-6 text-sm font-medium text-[var(--muted)]">
          <Link href="/" className="hover:text-[var(--foreground)]">
            Home
          </Link>
          <Link href="/upload" className="hover:text-[var(--foreground)]">
            Analyze
          </Link>
        </nav>
      </div>
    </header>
  );
}
