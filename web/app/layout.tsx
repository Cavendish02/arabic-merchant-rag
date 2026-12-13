import type { Metadata } from "next";
import { IBM_Plex_Sans_Arabic } from "next/font/google";
import Link from "next/link";
import { Logo } from "@/components/logo";
import "./globals.css";

const plex = IBM_Plex_Sans_Arabic({
  subsets: ["arabic", "latin"],
  weight: ["400", "500", "600", "700"],
  variable: "--font-plex",
  display: "swap",
});

export const metadata: Metadata = {
  title: "واحة | مساعد متجر يفهم لهجتك",
  description:
    "مساعد عربي للمتاجر الإلكترونية يجاوب العملاء بالفصحى والخليجي والمصري من سياسات المتجر، مع رقم المادة في كل جواب.",
};

const NAV = [
  { href: "/#how", label: "كيف يشتغل", wide: true },
  { href: "/#merchants", label: "للمتاجر", wide: true },
];

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="ar" dir="rtl" className={`${plex.variable} scroll-smooth`}>
      <body className="min-h-dvh font-sans">
        <header className="sticky top-0 z-20 border-b border-sand-200/80 bg-sand-50/85 backdrop-blur">
          <nav aria-label="الرئيسية" className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-5 py-2.5">
            <Link href="/" aria-label="واحة، الصفحة الرئيسية" className="rounded-lg">
              <Logo />
            </Link>
            <div className="flex items-center gap-1 text-sm">
              {NAV.map((n) => (
                <Link
                  key={n.href}
                  href={n.href}
                  className={`${n.wide ? "hidden sm:inline-flex" : "inline-flex"} min-h-10 items-center rounded-lg px-3 text-ink-soft transition hover:bg-sand-100 hover:text-ink`}
                >
                  {n.label}
                </Link>
              ))}
              <Link
                href="/#try"
                className="ms-1 inline-flex min-h-10 items-center rounded-xl bg-palm-700 px-4 font-medium text-sand-50 transition hover:bg-palm-900"
              >
                جرّب الآن
              </Link>
            </div>
          </nav>
        </header>
        {children}
        <footer className="mx-auto mt-20 flex max-w-6xl flex-col gap-4 border-t border-sand-200 px-5 py-8 text-sm text-ink-soft sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-center gap-3">
            <Logo />
          </div>
          <p className="max-w-md">متجر واحة متجر تجريبي. السياسات مكتوبة لهذا المشروع ولا تمثل أي متجر أو مزوّد دفع حقيقي.</p>
        </footer>
      </body>
    </html>
  );
}
