import { useState } from "react";
import type { MoodRow, Opportunity, SettlingRow } from "../api/types";
import { SENT_COLORS, num } from "../utils/format";

/** Horizontal stacked bar of sentiment counts. */
export function SentimentBar({ row, height = 14 }: { row: Pick<MoodRow, "positive" | "neutral" | "negative" | "mixed" | "uncertain" | "n">; height?: number }) {
  const parts: [string, number][] = [["Positive", row.positive], ["Neutral", row.neutral], ["Mixed", row.mixed], ["Negative", row.negative], ["Uncertain", row.uncertain]];
  return (
    <div className="sbar" style={{ height }} role="img" aria-label={parts.map(([k, v]) => `${v} ${k}`).join(", ")}>
      {parts.filter(([, v]) => v > 0).map(([k, v]) => (
        <span key={k} style={{ flex: v, background: SENT_COLORS[k] }} title={`${k}: ${num(v)} (${((100 * v) / row.n).toFixed(1)}%)`} />
      ))}
    </div>
  );
}

export function SentimentLegend({ items = ["Positive", "Neutral", "Mixed", "Negative"] }: { items?: string[] }) {
  return (
    <div className="legend">
      {items.map((k) => (
        <span key={k}><i style={{ background: SENT_COLORS[k] }} />{k}</span>
      ))}
    </div>
  );
}

/** Mood per row: stacked sentiment bar with the row label and count. */
export function MoodBars({ rows, labelWidth = 190, onPick }: { rows: MoodRow[]; labelWidth?: number; onPick?: (r: MoodRow) => void }) {
  return (
    <div className="moodbars">
      {rows.map((r) => (
        <div className="moodbars__row" key={r.key} style={{ gridTemplateColumns: `${labelWidth}px 1fr 78px` }}>
          {onPick ? (
            <button type="button" className="moodbars__label moodbars__label--btn" onClick={() => onPick(r)}>{r.label}<small>{num(r.n)} reviews</small></button>
          ) : (
            <span className="moodbars__label">{r.label}<small>{num(r.n)} reviews</small></span>
          )}
          <SentimentBar row={r} />
          <span className="moodbars__tag">{r.negative_share}% unhappy</span>
        </div>
      ))}
    </div>
  );
}

/** Unhappy (left, coral) vs positive (right, mint) review counts per row, on a shared scale. */
export function DivergingBars({ rows }: { rows: MoodRow[] }) {
  const max = Math.max(1, ...rows.map((r) => Math.max(r.negative + r.mixed, r.positive)));
  return (
    <div className="div">
      {rows.map((r) => (
        <div className="div__row" key={r.key}>
          <span className="div__label">{r.label}</span>
          <div className="div__bars" title={`${r.negative + r.mixed} unhappy (Negative + Mixed) and ${r.positive} positive of ${r.n} reviews`}>
            <span className="div__neg"><i style={{ width: `${(100 * (r.negative + r.mixed)) / max}%` }} /></span>
            <span className="div__pos"><i style={{ width: `${(100 * r.positive) / max}%` }} /></span>
          </div>
          <span className="div__n">{num(r.n)}</span>
        </div>
      ))}
    </div>
  );
}

const SCORE_PARTS = [
  { key: "frequency", label: "How many mention it", w: 0.25, color: "var(--violet)" },
  { key: "severity", label: "How unhappy they are", w: 0.2, color: "var(--neg)" },
  { key: "evidence_strength", label: "How strong the evidence is", w: 0.2, color: "var(--blue)" },
  { key: "settling_relevance", label: "About settling, owing or asking", w: 0.2, color: "var(--amber)" },
] as const;

export function scoreParts(o: Opportunity) {
  const p = o.prioritisation;
  return [
    ...SCORE_PARTS.map((s) => ({ label: s.label, color: s.color, points: 100 * s.w * p[s.key] })),
    { label: "Analyst impact judgement", color: "var(--pink)", points: 100 * 0.15 * (p.impact_judgement_1_to_5 / 5) },
  ];
}

/** Stacked bar showing which of the scoring ingredients pushed the score up. */
export function ScoreStack({ o, legend = false }: { o: Opportunity; legend?: boolean }) {
  const parts = scoreParts(o);
  return (
    <div>
      <div className="sbar sbar--score" role="img" aria-label={parts.map((p) => `${p.label}: ${p.points.toFixed(0)} points`).join(", ")}>
        {parts.map((p) => (
          <span key={p.label} style={{ flex: p.points, background: p.color }} title={`${p.label}: ${p.points.toFixed(1)} points`} />
        ))}
      </div>
      {legend && (
        <div className="legend legend--wrap">
          {parts.map((p) => (
            <span key={p.label}><i style={{ background: p.color }} />{p.label} · {p.points.toFixed(0)}</span>
          ))}
        </div>
      )}
    </div>
  );
}

/** Bubble chart: x = how many reviews mention it, y = how much of it is about settling, owing, asking or reminding, size = priority score. */
/** One colour per priority, far apart in hue: deep blue, amber and teal-grey are told apart by people with colour-blindness too. */
export const PRIO_COLOR: Record<string, string> = { High: "#1d3fbf", Medium: "#e08a00", Low: "#6b8a99" };

export function BubbleChart({ items, onPick, selected }: { items: Opportunity[]; onPick?: (id: string) => void; selected?: string | null }) {
  const [hover, setHover] = useState<string | null>(null);
  const W = 560, H = 390, L = 56, R = 18, T = 16, B = 50;
  const xs = items.map((o) => o.evidence.pct_of_dataset), ys = items.map((o) => o.evidence.talks_about_settling_pct);
  const xmin = 0, xmax = Math.max(...xs) * 1.18, ymin = 0, ymax = Math.max(...ys) * 1.2;
  const X = (v: number) => L + ((v - xmin) / (xmax - xmin)) * (W - L - R);
  const Y = (v: number) => T + (1 - (v - ymin) / (ymax - ymin)) * (H - T - B);
  const maxS = Math.max(...items.map((o) => o.prioritisation.score));
  const rad = (sc: number) => 13 + 17 * (sc / maxS) ** 2;
  const mx = X((xmin + xmax) / 2), my = Y((ymin + ymax) / 2);
  const active = items.find((o) => o.opportunity_id === (hover ?? selected));
  return (
    <div className="bubble">
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Opportunities by share of reviews and closeness to the settling metric">
        <rect x={L} y={T} width={W - L - R} height={H - T - B} rx="12" className="bubble__plot" />
        <line x1={mx} y1={T} x2={mx} y2={H - B} className="bubble__guide" />
        <line x1={L} y1={my} x2={W - R} y2={my} className="bubble__guide" />
        <text x={L + 10} y={T + 20} className="bubble__quad">Smaller, close to the metric: check</text>
        <text x={W - R - 10} y={T + 20} textAnchor="end" className="bubble__quad bubble__quad--hi">Widespread, close to the metric: act</text>
        <text x={L + 10} y={H - B - 12} className="bubble__quad">Smaller, less tied to the metric</text>
        <text x={W - R - 10} y={H - B - 12} textAnchor="end" className="bubble__quad">Widespread, less tied</text>
        {[0, 5, 10, 15, 20, 25, 30].filter((v) => v <= xmax).map((v) => <text key={v} x={X(v)} y={H - B + 16} textAnchor="middle" className="bubble__tick">{v}%</text>)}
        {[0, 10, 20, 30, 40, 50, 60].filter((v) => v <= ymax).map((v) => <text key={v} x={L - 8} y={Y(v) + 4} textAnchor="end" className="bubble__tick">{v}%</text>)}
        {items.map((o) => {
          const cx = X(o.evidence.pct_of_dataset), cy = Y(o.evidence.talks_about_settling_pct), r = rad(o.prioritisation.score);
          const on = o.opportunity_id === (hover ?? selected);
          return (
            <g key={o.opportunity_id} className={`bubble__dot ${on ? "is-on" : ""}`} onMouseEnter={() => setHover(o.opportunity_id)} onMouseLeave={() => setHover(null)}
               onClick={() => onPick?.(o.opportunity_id)} tabIndex={0} role="button" aria-label={`${o.opportunity_id} ${o.title}`} onKeyDown={(e) => e.key === "Enter" && onPick?.(o.opportunity_id)}>
              <circle cx={cx} cy={cy} r={r} fill={PRIO_COLOR[o.priority] ?? "#8a97a8"} fillOpacity={on ? 1 : 0.88} stroke="#fff" strokeWidth={on ? 3 : 2} />
              <text x={cx} y={cy + 4.5} textAnchor="middle" className="bubble__id">{o.opportunity_id}</text>
            </g>
          );
        })}
        <text x={(L + W - R) / 2} y={H - 8} textAnchor="middle" className="bubble__axis">Share of all reviews that mention it →</text>
        <text transform={`translate(13 ${(T + H - B) / 2}) rotate(-90)`} textAnchor="middle" className="bubble__axis">Reviews about settling or asking →</text>
      </svg>
      <div className="bubble__legend"><span><i style={{ background: PRIO_COLOR.High }} />High priority</span><span><i style={{ background: PRIO_COLOR.Medium }} />Medium</span><span><i style={{ background: PRIO_COLOR.Low }} />Low</span><span>Bigger bubble = higher score</span></div>
      <p className="bubble__tip">{active ? <><b>{active.opportunity_id} · {active.title}</b>: {num(active.evidence.reviews)} reviews ({active.evidence.pct_of_dataset}% of all), {active.evidence.talks_about_settling_pct}% about settling or asking, score {Math.round(active.prioritisation.score * 100)}</> : "Hover or click a bubble."}</p>
    </div>
  );
}

/** Heat grid: rows × columns, cell shade shows a percentage. */
export function HeatGrid({ rows, cols, cell }: { rows: { key: string; label: string; n: number }[]; cols: { key: string; label: string }[]; cell: (rowKey: string, colKey: string) => number }) {
  const max = Math.max(1, ...rows.flatMap((r) => cols.map((c) => cell(r.key, c.key))));
  return (
    <div className="heat" style={{ gridTemplateColumns: `minmax(88px, 1.3fr) repeat(${cols.length}, minmax(0, 1fr))` }}>
      <span />
      {cols.map((c) => <span key={c.key} className="heat__col">{c.label}</span>)}
      {rows.map((r) => (
        <div className="heat__rowwrap" key={r.key}>
          <span className="heat__row">{r.label}<small>n={num(r.n)}</small></span>
          {cols.map((c) => {
            const v = cell(r.key, c.key);
            const t = Math.min(1, v / max), lo = [229, 241, 247], hi = [24, 62, 168], bg = lo.map((a, i) => Math.round(a + (hi[i] - a) * t));
            return <span key={c.key} className="heat__cell" style={{ background: `rgb(${bg.join(",")})`, color: t > 0.5 ? "#fff" : "#10263a" }} title={`${r.label} · ${c.label}: ${v}%`}>{Math.round(v)}%</span>;
          })}
        </div>
      ))}
    </div>
  );
}

/** Donut of the four return-behaviour classes. */
export function Donut({ parts, size = 168 }: { parts: { label: string; value: number; color: string }[]; size?: number }) {
  const total = parts.reduce((a, p) => a + p.value, 0), r = 62, c = 2 * Math.PI * r;
  let off = 0;
  return (
    <svg width={size} height={size} viewBox="0 0 160 160" role="img" aria-label={parts.map((p) => `${p.label} ${p.value}`).join(", ")}>
      <circle cx="80" cy="80" r={r} fill="none" stroke="rgba(255,255,255,0.06)" strokeWidth="18" />
      {parts.map((p) => {
        const len = (p.value / total) * c;
        const el = <circle key={p.label} cx="80" cy="80" r={r} fill="none" stroke={p.color} strokeWidth="18" strokeDasharray={`${Math.max(len - 2, 0.5)} ${c}`} strokeDashoffset={-off} transform="rotate(-90 80 80)" />;
        off += len;
        return el;
      })}
      <text x="80" y="78" textAnchor="middle" className="donut__n">{num(total)}</text>
      <text x="80" y="96" textAnchor="middle" className="donut__l">reviews</text>
    </svg>
  );
}

/** Funnel of record counts, widths relative to the first step. */
export function Funnel({ steps }: { steps: { step: string; n: number; note: string }[] }) {
  const top = steps[0].n;
  return (
    <ol className="funnel">
      {steps.map((s, i) => (
        <li key={s.step}>
          <div className="funnel__bar" style={{ width: `${Math.max(14, (100 * s.n) / top)}%` }}><b>{num(s.n)}</b></div>
          <div className="funnel__text"><span>{i + 1}. {s.step}</span><small>{s.note}</small></div>
        </li>
      ))}
    </ol>
  );
}

/** Mood per year with the average star rating, so a drop or a rise over time can be seen. */
export function YearMood({ rows }: { rows: MoodRow[] }) {
  return (
    <div className="yearmood">
      <div className="yearmood__head"><span>Year</span><span>Mood of the reviews</span><span>Average rating</span></div>
      {rows.map((r) => (
        <div className="yearmood__row" key={r.key}>
          <span className="yearmood__year">{r.key}<small>{num(r.n)} reviews</small></span>
          <SentimentBar row={r} height={16} />
          <span className="yearmood__avg" title={r.rated ? `${r.rated} rated reviews` : "No star ratings"}>{r.avg_rating ? <><b>{r.avg_rating.toFixed(1)}</b> ★</> : "–"}</span>
        </div>
      ))}
    </div>
  );
}

/** Settling-speed split per row: Stays open (coral), Settles quickly (mint), Insufficient Evidence (grey), as shares of the row. */
export function SettlingBars({ rows, labelWidth = 170, onPick }: { rows: SettlingRow[]; labelWidth?: number; onPick?: (r: SettlingRow) => void }) {
  return (
    <div className="moodbars">
      {rows.map((r) => {
        const w = (v: number) => `${(100 * v) / Math.max(1, r.n)}%`;
        return (
          <div className="moodbars__row" key={r.key} style={{ gridTemplateColumns: `${labelWidth}px 1fr 84px` }}>
            {onPick ? (
              <button type="button" className="moodbars__label moodbars__label--btn" onClick={() => onPick(r)}>{r.label}<small>{num(r.n)} reviews</small></button>
            ) : (
              <span className="moodbars__label">{r.label}<small>{num(r.n)} reviews</small></span>
            )}
            <div className="setbar" role="img" aria-label={`${r.label}: ${r.open_share}% stays open, ${r.quick_share}% settles quickly`}>
              <i style={{ width: w(r.open), background: "var(--neg)" }} title={`Stays open: ${r.open}`} />
              <i style={{ width: w(r.quick), background: "var(--pos)" }} title={`Settles quickly: ${r.quick}`} />
              <i style={{ width: w(r.insufficient), background: "#c9cfdc" }} title={`Insufficient Evidence: ${r.insufficient}`} />
            </div>
            <span className="moodbars__tag">{r.open_share}% open</span>
          </div>
        );
      })}
    </div>
  );
}

/** Star split: how many ratings of 5, 4, 3, 2 and 1 stars. */
export function RatingBars({ dist }: { dist: Record<string, number> }) {
  const stars = ["5", "4", "3", "2", "1"], total = stars.reduce((a, k) => a + (dist[k] ?? 0), 0) || 1, max = Math.max(1, ...stars.map((k) => dist[k] ?? 0));
  const tone: Record<string, string> = { "5": "#0e9f76", "4": "#7cc9ae", "3": "#c9cfdc", "2": "#f0a79a", "1": "#d9534a" };
  return (
    <div className="ratingbars" role="img" aria-label={stars.map((k) => `${dist[k] ?? 0} ${k}-star`).join(", ")}>
      {stars.map((k) => (
        <div className="ratingbars__row" key={k}>
          <span>{k} ★</span>
          <div className="ratingbars__track"><i style={{ width: `${(100 * (dist[k] ?? 0)) / max}%`, background: tone[k] }} /></div>
          <span className="ratingbars__n">{num(dist[k] ?? 0)} <small>{Math.round((100 * (dist[k] ?? 0)) / total)}%</small></span>
        </div>
      ))}
    </div>
  );
}

/** Sequential blue: light for small values, deep for large ones. Used for the unmet-needs bars. */
export function scaleBlue(t: number) {
  const lo = [150, 190, 232], hi = [24, 62, 168], c = lo.map((a, i) => Math.round(a + (hi[i] - a) * Math.min(1, Math.max(0, t))));
  return `rgb(${c.join(",")})`;
}

/** Average star rating per year as a line, with the 5-star scale fixed so a fall or a rise looks as big as it is. */
export function RatingLine({ rows }: { rows: MoodRow[] }) {
  const pts = rows.filter((r) => r.avg_rating && r.rated >= 15);
  if (pts.length < 2) return null;
  const W = 520, H = 190, L = 34, R = 14, T = 14, B = 28, lo = 1, hi = 5;
  const X = (i: number) => L + (i / (pts.length - 1)) * (W - L - R), Y = (v: number) => T + (1 - (v - lo) / (hi - lo)) * (H - T - B);
  const path = pts.map((r, i) => `${i ? "L" : "M"}${X(i).toFixed(1)} ${Y(r.avg_rating!).toFixed(1)}`).join(" ");
  const worst = pts.reduce((a, b) => (b.avg_rating! < a.avg_rating! ? b : a));
  return (
    <svg className="ratingline" viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`Average star rating by year: ${pts.map((r) => `${r.key} ${r.avg_rating}`).join(", ")}`}>
      {[1, 2, 3, 4, 5].map((v) => <g key={v}><line x1={L} x2={W - R} y1={Y(v)} y2={Y(v)} className="ratingline__grid" /><text x={L - 8} y={Y(v) + 4} textAnchor="end" className="ratingline__tick">{v}★</text></g>)}
      <path d={path} className="ratingline__path" />
      {pts.map((r, i) => (
        <g key={r.key}>
          <circle cx={X(i)} cy={Y(r.avg_rating!)} r={r === worst ? 5.5 : 4} className={r === worst ? "ratingline__dot ratingline__dot--low" : "ratingline__dot"} />
          {(i % 2 === 0 || r === worst) && <text x={X(i)} y={H - 8} textAnchor="middle" className="ratingline__tick">{r.key.slice(2) === "" ? r.key : `'${r.key.slice(2)}`}</text>}
          {r === worst && <text x={X(i)} y={Y(r.avg_rating!) + 18} textAnchor="middle" className="ratingline__low">{r.avg_rating!.toFixed(1)}</text>}
        </g>
      ))}
    </svg>
  );
}
