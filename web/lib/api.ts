export type Source = {
  citation: string;
  doc_title: string;
  article_title: string;
  text: string;
  score: number;
};

export type SearchResponse = { hits: Source[]; latency_ms: number };

export type AskResponse = {
  answer: string;
  citations: string[];
  refused: boolean;
  sources: Source[];
  retrieval_ms: number;
  generation_ms: number;
  prompt_tokens: number;
  output_tokens: number;
  cost_usd: number;
};

async function post<T>(path: string, body: unknown): Promise<T> {
  const res = await fetch(`/api${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error(`${res.status} ${await res.text()}`);
  return (await res.json()) as T;
}

export const search = (query: string, k = 5) => post<SearchResponse>("/search", { query, k });
export const ask = (question: string, k = 3) => post<AskResponse>("/ask", { question, k });

/** Split an answer into text and [citation] tokens so citations render as links. */
export function splitCitations(answer: string): Array<{ text: string; cite?: string }> {
  const parts: Array<{ text: string; cite?: string }> = [];
  const re = /\[([A-Za-z0-9_/.\-]+#\d+)\]/g;
  let last = 0;
  for (const m of answer.matchAll(re)) {
    if (m.index! > last) parts.push({ text: answer.slice(last, m.index) });
    parts.push({ text: m[0], cite: m[1] });
    last = m.index! + m[0].length;
  }
  if (last < answer.length) parts.push({ text: answer.slice(last) });
  return parts;
}
