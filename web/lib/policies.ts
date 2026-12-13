export const POLICY: Record<string, { label: string; chip: string; dot: string }> = {
  "store/shipping": { label: "الشحن", chip: "bg-sky-100 text-sky-700", dot: "bg-sky-600" },
  "store/returns": { label: "الإرجاع", chip: "bg-date-100 text-date-700", dot: "bg-date-600" },
  "store/payments": { label: "الدفع", chip: "bg-palm-100 text-palm-700", dot: "bg-palm-600" },
  "store/orders": { label: "الطلبات والفواتير", chip: "bg-rose-100 text-rose-600", dot: "bg-rose-600" },
};

export function policyOf(citation: string) {
  const doc = citation.split("#")[0];
  return POLICY[doc] ?? { label: doc, chip: "bg-sand-100 text-ink-soft", dot: "bg-ink-soft" };
}

export function articleNo(citation: string) {
  return citation.split("#")[1] ?? "";
}
