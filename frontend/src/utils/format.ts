export const num = (n: number) => n.toLocaleString("en-IN");
export const pct = (n: number, d = 1) => `${n.toFixed(d).replace(/\.0$/, "")}%`;
export const SENT_COLORS: Record<string, string> = { Positive: "var(--pos)", Neutral: "var(--neu)", Mixed: "var(--mix)", Negative: "var(--neg)", Uncertain: "var(--unc)", Unclear: "var(--unc)" };

export function shortDate(d: string | null) {
  if (!d) return "undated";
  const dt = new Date(d + "T00:00:00");
  return isNaN(+dt) ? d : dt.toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" });
}

export const SOURCE_SHORT: Record<string, string> = { "Google Play Store": "Google Play", YouTube: "YouTube", "Articles and blogs": "Articles", Reddit: "Reddit" };

/** Short readable label for a long theme name. */
export const THEME_SHORT: Record<string, string> = {
  T1: "Adding and recording",
  T2: "Trusting the balance",
  T3: "Settling up in practice",
  T4: "Chasing and awkwardness",
  T5: "What already works",
};

/** A short name and a plain-words gloss per theme, used inside the generated brief. */
export const THEME_PLAIN: Record<string, { name: string; gloss: string }> = {
  T1: { name: "Adding expenses", gloss: "the free plan's daily limit, trips in several currencies and unequal splits" },
  T2: { name: "Trusting the balance", gloss: "wrong totals, sync errors and debts that are hard to follow" },
  T3: { name: "Paying back", gloss: "the settle-up flow and paying through UPI, PayPal or bank transfer" },
  T4: { name: "Asking for money", gloss: "chasing people and the awkwardness of asking" },
  T5: { name: "What already works", gloss: "what people like and want to keep" },
};

export function plural(n: number, one: string, many = one + "s") {
  return `${num(n)} ${n === 1 ? one : many}`;
}
