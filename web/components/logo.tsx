// Wāha logomark: a speech bubble holding a palm, an oasis that answers.
export function LogoMark({ className = "size-9" }: { className?: string }) {
  return (
    <svg viewBox="0 0 40 40" className={className} aria-hidden focusable="false">
      <path
        d="M9 3h22a7 7 0 0 1 7 7v15a7 7 0 0 1-7 7h-2.5v5.2a.8.8 0 0 1-1.3.6L20.6 32H9a7 7 0 0 1-7-7V10a7 7 0 0 1 7-7z"
        className="fill-palm-700"
      />
      <g fill="none" strokeLinecap="round" strokeWidth="2.1" className="stroke-sand-50">
        <path d="M20.4 26.5c.6-3.6.7-7.4-.3-11" />
        <path d="M20.1 15.5c-3.4-3.3-7.6-3.3-10.3-.6" />
        <path d="M20.1 15.5c3.4-3.3 7.6-3.3 10.3-.6" />
        <path d="M20.1 15.5c-1.6-3.6-4.6-5.4-8-5" />
        <path d="M20.1 15.5c1.6-3.6 4.6-5.4 8-5" />
      </g>
      <path d="M11.5 27.2c5.6-2 11.4-2 17 0" fill="none" strokeLinecap="round" strokeWidth="1.6" className="stroke-date-100" />
    </svg>
  );
}

export function Logo() {
  return (
    <span className="flex items-center gap-2.5">
      <LogoMark />
      <span className="flex flex-col leading-none">
        <span className="text-lg font-bold tracking-tight text-ink">واحة</span>
        <span className="mt-1 text-[0.7rem] font-medium text-ink-soft">مساعد المتجر</span>
      </span>
    </span>
  );
}
