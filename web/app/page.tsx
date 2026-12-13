"use client";

import { useEffect, useRef, useState } from "react";
import { LogoMark } from "@/components/logo";
import { ask, search, splitCitations, type AskResponse, type Source } from "@/lib/api";
import { articleNo, policyOf } from "@/lib/policies";
import { HEADLINE } from "@/lib/results";

// Questions customers write, in their own dialect. Answers come from the live API.
const COMMON = [
  "ودي أرجّع الطلب، وش المدة المسموحة للإرجاع؟",
  "الشحنة وصلتلي مكسورة، أعمل إيه؟",
  "هل يمكن تقسيط المشتريات عبر تابي؟",
  "أبغى فاتورة ضريبية باسم شركتي",
];

// The looping example. Each answer is the article the running API returns first for that question.
const DEMO = [
  {
    dialect: "مصري",
    q: "الشحنة وصلتلي مكسورة، أعمل إيه؟",
    cite: "store/shipping#7",
    title: "الشحنة التالفة",
    text: "إذا وصلت الشحنة تالفة أو مكسورة، يصورها العميل ويتواصل مع خدمة العملاء خلال 48 ساعة من الاستلام، ويرسل المتجر بديلًا دون رسوم إضافية.",
  },
  {
    dialect: "خليجي",
    q: "أبغى فاتورة ضريبية باسم شركتي",
    cite: "store/orders#2",
    title: "الفاتورة الضريبية للمنشآت",
    text: "إذا كان العميل منشأة مسجلة في ضريبة القيمة المضافة، يضيف اسم المنشأة والرقم الضريبي المكون من 15 رقمًا قبل إتمام الطلب، لتصدر الفاتورة الضريبية باسم المنشأة.",
  },
  {
    dialect: "فصحى",
    q: "كم مدة الإرجاع؟",
    cite: "store/returns#1",
    title: "مدة الإرجاع",
    text: "يحق للعميل إرجاع المنتج خلال 15 يومًا من تاريخ الاستلام، بشرط أن يكون غير مستخدم وفي تغليفه الأصلي.",
  },
];

const HOLD_MS = 4500;

type View = { kind: "answer"; res: AskResponse } | { kind: "article"; hits: Source[] } | { kind: "none" };

function SourceTag({ citation }: { citation: string }) {
  const p = policyOf(citation);
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-medium ${p.chip}`}>
      <span aria-hidden className={`size-1.5 rounded-full ${p.dot}`} />
      سياسة {p.label}، مادة {articleNo(citation)}
    </span>
  );
}

function Typing() {
  return (
    <span className="typing inline-flex gap-1 py-1" aria-hidden>
      <span className="size-2 rounded-full bg-palm-600" />
      <span className="size-2 rounded-full bg-palm-600" />
      <span className="size-2 rounded-full bg-palm-600" />
    </span>
  );
}

function CustomerBubble({ children, tag }: { children: React.ReactNode; tag?: string }) {
  return (
    <div className="bubble-in max-w-[88%] self-end rounded-2xl rounded-bl-md bg-sand-100 px-4 py-3">
      {tag && <span className="mb-1 block text-xs font-medium text-ink-soft">{tag}</span>}
      <p className="text-[1.05rem] leading-relaxed">{children}</p>
    </div>
  );
}

function AssistantRow({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex max-w-[94%] items-start gap-2.5 self-start">
      <LogoMark className="mt-0.5 size-8 shrink-0" />
      <div className="min-w-0 flex-1">{children}</div>
    </div>
  );
}

function ArticleBubble({ cite, title, text }: { cite: string; title: string; text: string }) {
  return (
    <div className="bubble-in rounded-2xl rounded-tr-md border border-palm-600/15 bg-palm-50/70 px-4 py-3.5">
      <SourceTag citation={cite} />
      <p className="mt-2 font-semibold">{title}</p>
      <p className="mt-1 leading-relaxed text-ink/90">{text}</p>
    </div>
  );
}

// Reduced motion keeps the typing and the dialect cycle (content, not movement); CSS drops slides and lifts.
function Demo({ onTry }: { onTry: (q: string) => void }) {
  const [i, setI] = useState(0);
  const [n, setN] = useState(0);
  const [phase, setPhase] = useState<"type" | "think" | "answer">("type");
  const d = DEMO[i];

  useEffect(() => {
    let t: ReturnType<typeof setTimeout>;
    if (phase === "type") {
      t = n < d.q.length ? setTimeout(() => setN(n + 1), 38) : setTimeout(() => setPhase("think"), 250);
    } else if (phase === "think") {
      t = setTimeout(() => setPhase("answer"), 900);
    } else {
      t = setTimeout(() => {
        setI((i + 1) % DEMO.length);
        setN(0);
        setPhase("type");
      }, HOLD_MS);
    }
    return () => clearTimeout(t);
  }, [phase, n, i, d.q.length]);

  function pick(k: number) {
    setI(k);
    setN(0);
    setPhase("type");
  }

  return (
    <div
      className="flex flex-1 flex-col"
    >
      <div className="flex items-center justify-between gap-3 border-b border-sand-200 px-4 py-3 sm:px-5">
        <div role="group" aria-label="اختر لهجة المثال" className="flex gap-1 rounded-xl bg-sand-100 p-1">
          {DEMO.map((x, k) => (
            <button
              key={x.dialect}
              onClick={() => pick(k)}
              aria-pressed={k === i}
              className={`relative min-h-9 overflow-hidden rounded-lg px-3 text-sm transition ${k === i ? "bg-white font-medium text-ink shadow-sm" : "text-ink-soft hover:text-ink"}`}
            >
              {x.dialect}
              {k === i && phase === "answer" && (
                <span
                  key={`${i}-bar`}
                  aria-hidden
                  className="progress absolute inset-x-2 bottom-0.5 h-0.5 rounded-full bg-palm-600/50"
                  style={{ animationDuration: `${HOLD_MS}ms` }}
                />
              )}
            </button>
          ))}
        </div>
        <span className="text-xs text-ink-soft">مثال حي</span>
      </div>

      <p className="sr-only">
        مثال: عميل يكتب بالـ{d.dialect} «{d.q}»، والمساعد يرد بـ{d.title} من سياسة المتجر.
      </p>

      <div aria-hidden className="flex flex-1 flex-col gap-4 px-4 py-5 sm:px-5">
        <CustomerBubble key={`q-${i}`} tag={d.dialect}>
          {d.q.slice(0, n)}
          {phase === "type" && <span className="caret text-palm-700" />}
        </CustomerBubble>
        {phase !== "type" && (
          <AssistantRow>
            {phase === "think" ? (
              <div className="bubble-in inline-flex rounded-2xl rounded-tr-md bg-palm-50 px-4 py-2.5">
                <Typing />
              </div>
            ) : (
              <ArticleBubble key={`a-${i}`} cite={d.cite} title={d.title} text={d.text} />
            )}
          </AssistantRow>
        )}
      </div>

      <div className="border-t border-sand-200 px-4 py-3 sm:px-5">
        <button
          onClick={() => onTry(d.q)}
          className="inline-flex min-h-10 items-center gap-2 rounded-lg px-2 text-sm font-medium text-palm-700 transition hover:bg-palm-50"
        >
          اسأل هذا السؤال بنفسك
          <svg viewBox="0 0 16 16" className="size-4 rotate-180" aria-hidden>
            <path d="M3 8h10M9 4l4 4-4 4" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
        </button>
      </div>
    </div>
  );
}

function Related({ items }: { items: Source[] }) {
  if (!items.length) return null;
  return (
    <div className="bubble-in mt-3">
      <p className="mb-1.5 text-sm text-ink-soft">مواد مرتبطة</p>
      <ul className="divide-y divide-sand-200 overflow-hidden rounded-2xl border border-sand-200 bg-white">
        {items.map((s) => (
          <li key={s.citation}>
            <details className="group">
              <summary className="flex min-h-11 cursor-pointer list-none items-center justify-between gap-3 px-3.5 py-2.5 text-sm hover:bg-sand-50 [&::-webkit-details-marker]:hidden">
                <span className="font-medium">{s.article_title}</span>
                <span className="flex shrink-0 items-center gap-2">
                  <SourceTag citation={s.citation} />
                  <svg viewBox="0 0 16 16" className="size-4 text-ink-soft transition group-open:rotate-180" aria-hidden>
                    <path d="M4 6l4 4 4-4" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
                  </svg>
                </span>
              </summary>
              <p className="px-3.5 pb-3 text-sm leading-relaxed text-ink-soft">{s.text}</p>
            </details>
          </li>
        ))}
      </ul>
    </div>
  );
}

const STEPS = [
  { t: "يسأل العميل بلهجته", d: "فصحى أو خليجي أو مصري، بالكلمات اللي يستخدمها فعلًا." },
  { t: "واحة تبحث في سياساتك", d: "في سياسات الشحن والإرجاع والدفع والفواتير الخاصة بمتجرك، مو في الإنترنت." },
  { t: "جواب مع رقم المادة", d: "العميل يشوف المادة اللي اعتمد عليها الجواب، ويقدر يتأكد بنفسه." },
];

const FEATURES = [
  { t: "يفهم لهجات عملائك", d: "فصحى وخليجي ومصري، بالكلمات اللي يكتبها العميل فعلًا." },
  { t: "ما يألّف أجوبة", d: "يجاوب من سياساتك فقط. وإذا ما لقى جواب مؤكد، يقول كذا ويحوّل العميل لخدمة العملاء." },
  { t: "جاهز للربط مع أنظمتك", d: "يتابع حالة الطلب بعد التحقق من جوال العميل، ويراجع بيانات الفاتورة الضريبية." },
  { t: "جودة تُقاس مع كل تحديث", d: "كل تحديث يُختبر تلقائيًا بأسئلة من كل لهجة قبل ما يوصل لعملائك." },
];

export default function Home() {
  const [q, setQ] = useState("");
  const [asked, setAsked] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [drafting, setDrafting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [view, setView] = useState<View | null>(null);
  const genOk = useRef(true); // generation needs a local model; skip it once it is found missing
  const reqId = useRef(0);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const panelRef = useRef<HTMLDivElement>(null);

  function reveal() {
    requestAnimationFrame(() => {
      const el = panelRef.current;
      if (!el) return;
      const r = el.getBoundingClientRect();
      if (r.top >= 64 && r.top < window.innerHeight * 0.6) return;
      el.scrollIntoView({ block: "start" });
    });
  }

  async function run(question = q) {
    if (!question.trim()) return inputRef.current?.focus();
    const id = ++reqId.current;
    const current = () => id === reqId.current;
    setAsked(question.trim());
    setLoading(true);
    setError(null);
    setView(null);
    reveal();

    // The policy text comes back fast; a generated answer replaces it when the local model responds.
    const answerP = genOk.current ? ask(question, 3) : null;
    setDrafting(!!answerP);
    answerP
      ?.then((res) => {
        if (!current()) return;
        setError(null);
        setView({ kind: "answer", res });
      })
      .catch(() => {
        genOk.current = false;
      })
      .finally(() => current() && setDrafting(false));

    try {
      const r = await search(question, 4);
      if (!current()) return;
      setView((v) => (v?.kind === "answer" ? v : r.hits.length ? { kind: "article", hits: r.hits } : { kind: "none" }));
    } catch {
      if (current()) setError("ما قدرنا نوصل للمساعد الحين. تأكد من اتصالك وجرّب مرة ثانية.");
    } finally {
      if (current()) setLoading(false);
    }
  }

  function tryQuestion(text: string) {
    setQ(text);
    run(text);
  }

  const status = loading
    ? "جاري البحث في سياسات المتجر…"
    : error
      ? ""
      : view?.kind === "answer"
        ? "الجواب جاهز."
        : view?.kind === "article"
          ? `أقرب مادة: ${view.hits[0].article_title}.`
          : view?.kind === "none"
            ? "ما لقينا مادة تطابق سؤالك."
            : "";

  return (
    <main>
      {/* Hero: pitch + ask on one side, the conversation on the other */}
      <section id="try" className="mx-auto grid max-w-6xl scroll-mt-20 gap-8 px-5 pt-10 pb-16 lg:grid-cols-[1fr_1.05fr] lg:gap-12 lg:pt-16">
        <div className="flex flex-col">
          <h1 className="text-[2rem] font-bold leading-[1.25] text-balance sm:text-5xl sm:leading-[1.2]">
            عملاؤك يسألون بلهجتهم، وواحة تجاوبهم من سياساتك.
          </h1>
          <p className="mt-4 max-w-xl text-lg leading-relaxed text-ink-soft text-pretty">
            مساعد عربي للمتاجر الإلكترونية يفهم الفصحى والخليجي والمصري، ويرد من سياسات الشحن والإرجاع والدفع والفواتير، مع رقم
            المادة في كل جواب.
          </p>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              run();
            }}
            className="mt-8 rounded-3xl border border-sand-200 bg-white p-2 shadow-[0_12px_32px_-16px_rgba(31,42,36,0.2)] transition focus-within:border-palm-600/60 focus-within:ring-4 focus-within:ring-palm-600/15"
          >
            <label htmlFor="q" className="block px-4 pt-3 text-sm font-medium text-ink-soft">
              جرّبه كأنك عميل
            </label>
            <textarea
              id="q"
              ref={inputRef}
              rows={2}
              value={q}
              onChange={(e) => setQ(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) {
                  e.preventDefault();
                  run();
                }
              }}
              placeholder="اكتب سؤالك بأي لهجة…"
              maxLength={500}
              className="block w-full resize-none bg-transparent px-4 pt-1.5 text-lg placeholder:text-ink-soft focus:outline-none"
            />
            <div className="flex justify-end px-2 pb-2">
              <button
                disabled={loading}
                className="inline-flex min-h-11 items-center gap-2 rounded-2xl bg-palm-700 px-6 font-medium text-sand-50 transition hover:bg-palm-900 active:scale-[0.98] disabled:opacity-60"
              >
                {loading && (
                  <span aria-hidden className="size-4 animate-spin rounded-full border-2 border-sand-50/40 border-t-sand-50" />
                )}
                اسأل
              </button>
            </div>
          </form>

          <div className="mt-5">
            <p className="mb-2 text-sm text-ink-soft">أسئلة يكتبها العملاء فعلًا:</p>
            <div className="flex flex-wrap gap-2">
              {COMMON.map((c) => (
                <button
                  key={c}
                  onClick={() => tryQuestion(c)}
                  className="min-h-10 rounded-full border border-sand-200 bg-white/70 px-3.5 text-sm transition hover:-translate-y-0.5 hover:border-palm-600/40 hover:bg-white"
                >
                  {c}
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Conversation panel */}
        <div
          ref={panelRef}
          className="relative flex min-h-[22rem] scroll-mt-20 flex-col overflow-hidden rounded-[1.75rem] border border-sand-200 bg-white shadow-[0_24px_60px_-28px_rgba(31,42,36,0.35)] lg:sticky lg:top-24 lg:min-h-[26rem] lg:self-start"
        >
          <p role="status" aria-live="polite" className="sr-only">
            {status}
          </p>
          {asked === null ? (
            <Demo onTry={tryQuestion} />
          ) : (
            <div className="flex flex-1 flex-col">
              <div className="flex items-center justify-between gap-3 border-b border-sand-200 px-4 py-3 sm:px-5">
                <span className="text-sm font-medium">محادثتك</span>
                <button
                  onClick={() => {
                    reqId.current++;
                    setAsked(null);
                    setView(null);
                    setLoading(false);
                    setError(null);
                  }}
                  className="min-h-9 rounded-lg px-2.5 text-sm text-ink-soft transition hover:bg-sand-100 hover:text-ink"
                >
                  رجوع للمثال
                </button>
              </div>
              <div className="flex flex-1 flex-col gap-4 px-4 py-5 sm:px-5">
                <CustomerBubble key={`ask-${asked}`}>{asked}</CustomerBubble>
                <AssistantRow>
                  {loading && (
                    <div className="bubble-in inline-flex rounded-2xl rounded-tr-md bg-palm-50 px-4 py-2.5">
                      <Typing />
                    </div>
                  )}
                  {error && !loading && (
                    <p role="alert" className="bubble-in rounded-2xl rounded-tr-md border border-date-600/30 bg-date-100/60 px-4 py-3 text-date-700">
                      {error}
                    </p>
                  )}
                  {view?.kind === "answer" && !loading && (
                    <>
                      <div
                        className={`bubble-in rounded-2xl rounded-tr-md border px-4 py-3.5 ${view.res.refused ? "border-sand-300 bg-sand-50" : "border-palm-600/15 bg-palm-50/70"}`}
                      >
                        <p className="leading-relaxed">
                          {splitCitations(view.res.answer).map((p, k) =>
                            p.cite ? (
                              <span key={k} className="mx-0.5 align-middle">
                                <SourceTag citation={p.cite} />
                              </span>
                            ) : (
                              <span key={k}>{p.text}</span>
                            ),
                          )}
                        </p>
                      </div>
                      <Related items={view.res.sources} />
                    </>
                  )}
                  {view?.kind === "article" && !loading && (
                    <>
                      <ArticleBubble cite={view.hits[0].citation} title={view.hits[0].article_title} text={view.hits[0].text} />
                      {drafting && (
                        <p className="mt-2 flex items-center gap-2 text-sm text-ink-soft">
                          <span aria-hidden className="size-1.5 animate-pulse rounded-full bg-palm-600" />
                          نجهّز جواب مختصر من هذي المواد…
                        </p>
                      )}
                      <Related items={view.hits.slice(1, 4)} />
                    </>
                  )}
                  {view?.kind === "none" && !loading && (
                    <div className="bubble-in rounded-2xl rounded-tr-md border border-sand-200 bg-sand-50 px-4 py-3">
                      <p className="font-medium">ما لقيت مادة تجاوب سؤالك في سياسات المتجر.</p>
                      <p className="mt-1 text-sm text-ink-soft">جرّب تصيغه بكلمات ثانية، أو تواصل مع خدمة العملاء.</p>
                    </div>
                  )}
                </AssistantRow>
              </div>
            </div>
          )}
        </div>
      </section>

      {/* How it works */}
      <section id="how" className="scroll-mt-20 border-y border-sand-200 bg-white/60">
        <div className="mx-auto max-w-6xl px-5 py-16">
          <h2 className="text-2xl font-bold sm:text-3xl">كيف يشتغل</h2>
          <ol className="mt-8 grid gap-8 md:grid-cols-3 md:gap-6">
            {STEPS.map((s, k) => (
              <li key={s.t} className="relative">
                <div className="flex items-center gap-3">
                  <span className="grid size-9 shrink-0 place-items-center rounded-full bg-palm-700 font-semibold text-sand-50 tabular-nums">
                    {k + 1}
                  </span>
                  {k < STEPS.length - 1 && <span aria-hidden className="hidden h-px flex-1 bg-sand-300 md:block" />}
                </div>
                <h3 className="mt-4 text-lg font-semibold">{s.t}</h3>
                <p className="mt-1.5 leading-relaxed text-ink-soft">{s.d}</p>
              </li>
            ))}
          </ol>
        </div>
      </section>

      {/* For merchants */}
      <section id="merchants" className="mx-auto grid max-w-6xl scroll-mt-20 gap-10 px-5 py-16 lg:grid-cols-[0.9fr_1.1fr]">
        <div>
          <h2 className="text-2xl font-bold sm:text-3xl text-balance">لأصحاب المتاجر: مساعد يرد من سياساتك أنت.</h2>
          <p className="mt-3 max-w-md leading-relaxed text-ink-soft">
            تضيف سياسات متجرك، وواحة ترد على أسئلة العملاء المتكررة بنفس الكلام المكتوب فيها، وتوضّح المصدر عشان العميل يثق
            بالجواب.
          </p>
          <div className="mt-8 max-w-sm rounded-3xl border border-sand-200 bg-white p-6">
            <span className="block text-5xl font-bold tabular-nums text-palm-700" dir="ltr">
              {(HEADLINE.value * 100).toFixed(1)}%
            </span>
            <span className="mt-2 block leading-relaxed">
              من {HEADLINE.n} سؤال جديد بثلاث لهجات، كانت المادة الصحيحة بين أول 5 مواد يرجعها المساعد.
            </span>
          </div>
        </div>
        <ul className="grid gap-x-8 gap-y-8 sm:grid-cols-2">
          {FEATURES.map((f) => (
            <li key={f.t} className="border-t-2 border-palm-600/70 pt-4">
              <h3 className="text-lg font-semibold">{f.t}</h3>
              <p className="mt-1.5 leading-relaxed text-ink-soft">{f.d}</p>
            </li>
          ))}
        </ul>
      </section>
    </main>
  );
}
