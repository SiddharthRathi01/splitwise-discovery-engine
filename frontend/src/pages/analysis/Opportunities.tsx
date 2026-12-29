import { useState } from "react";
import type { Opportunity } from "../../api/types";
import { BubbleChart, ScoreStack, SentimentBar } from "../../components/charts";
import type { DrawerTarget } from "../../components/CommentsDrawer";
import { Async, Card, Chip, QuoteCard, Section } from "../../components/ui";
import { useApi } from "../../hooks/useApi";
import { THEME_SHORT, num, pct } from "../../utils/format";

const score = (o: Opportunity) => Math.round(o.prioritisation.score * 100);
const PRIORITY_TONE = { High: "violet", Medium: "blue", Low: "plain" } as const;

function sentRow(o: Opportunity) {
  const s = o.evidence.sentiment;
  return { positive: s.Positive.n, neutral: s.Neutral.n, negative: s.Negative.n, mixed: s.Mixed.n, uncertain: s.Uncertain.n, n: o.evidence.reviews };
}

const REC_TONE = { "Start now": "violet", "Quick win": "pos", "Plan next": "blue", "Validate first": "amber" } as const;

function OppDetail({ o }: { o: Opportunity }) {
  const d = useApi<Opportunity>(`/opportunities/${o.opportunity_id}`);
  const pm = o.pm_brief, ev = o.evidence;
  return (
    <div className="opp__detail pm">
      <div className="pm__head">
        <Chip tone={REC_TONE[pm.recommendation]}>{pm.recommendation}</Chip>
        <Chip>Effort {pm.effort} · {pm.effort_note}</Chip>
        <Chip tone={pm.evidence_confidence === "High" ? "pos" : pm.evidence_confidence === "Medium" ? "mix" : "neg"}>Evidence confidence: {pm.evidence_confidence}</Chip>
      </div>
      <div className="pm__grid pm__grid--a">
        <div>
          <h4>The problem</h4>
          <p>{pm.problem}</p>
          <p><b>Who feels it.</b> {pm.who_is_affected}</p>
          <div className="mini">
            <span><b>{num(ev.reviews)}</b> reviews ({pct(ev.pct_of_dataset)} of the dataset)</span><span><b>{pct(ev.negative_share_pct)}</b> negative</span>
            <span><b>{pct(ev.talks_about_settling_pct)}</b> talk about settling, owing, asking or reminding (whole dataset: {pct(ev.baseline_talks_about_settling_pct)})</span>
          </div>
          <div className="chips">{Object.entries(o.top_group_types_in_evidence).map(([k, v]) => <Chip key={k}>{k} · {v}</Chip>)}</div>
        </div>
        <div>
          <h4>Why it happens <Chip tone="amber">hypotheses to test</Chip></h4>
          <ul className="bullets">{pm.why_it_happens_hypotheses.map((x) => <li key={x}>{x}</li>)}</ul>
          <h4>What made the priority score</h4>
          <ScoreStack o={o} legend />
        </div>
      </div>
      <h4>What we would build</h4>
      <ol className="pm__proposal">{pm.proposal.map((x) => <li key={x.title}><b>{x.title}.</b> {x.what}</li>)}</ol>
      <div className="pm__grid pm__grid--b">
        <div><h4>Why it should help expenses settle <Chip tone="amber">hypothesis</Chip></h4><p>{pm.why_it_should_help_settling}</p></div>
        <div><h4>Success looks like</h4><p>{pm.success_looks_like}</p><p className="pm__note"><b>Watch out.</b> {pm.watch_outs}</p></div>
      </div>
      <h4>What people actually said</h4>
      <Async state={d}>{(x) => <div className="quotes">{(x.evidence_quotes ?? []).slice(0, 4).map((e) => <QuoteCard key={e.evidence_id} e={e} />)}</div>}</Async>
      <p className="pm__note">{pm.labels}</p>
    </div>
  );
}

export function OpportunityList({ items, onOpen }: { items: Opportunity[]; onOpen: (t: DrawerTarget) => void }) {
  const [open, setOpen] = useState<string | null>(items[0]?.opportunity_id ?? null);
  return (
    <div className="opps">
      {items.map((o) => {
        const on = open === o.opportunity_id;
        return (
          <article className={`opp opp--${o.priority.toLowerCase()} ${on ? "is-open" : ""}`} key={o.opportunity_id}>
            <button type="button" className="opp__head" aria-expanded={on} onClick={() => setOpen(on ? null : o.opportunity_id)}>
              <span className="opp__rank">{String(o.priority_rank).padStart(2, "0")}</span>
              <span className="opp__main">
                <span className="opp__title">{o.title}</span>
                <span className="opp__chips"><Chip tone={PRIORITY_TONE[o.priority]}>{o.priority} priority</Chip><Chip>{THEME_SHORT[o.evidence.related_theme]}</Chip></span>
                <span className="opp__meta">{num(o.evidence.reviews)} reviews · {pct(o.evidence.pct_of_dataset)} of the dataset · {pct(o.evidence.negative_share_pct)} negative · {o.pm_brief.recommendation} · effort {o.pm_brief.effort}</span>
                <ScoreStack o={o} />
              </span>
              <span className="opp__score"><b>{score(o)}</b><small>PRIORITY</small></span>
            </button>
            {on && (
              <div className="opp__body">
                <div className="opp__read">
                  <div><b>Read the actual comments behind this priority</b><span>{num(o.evidence.reviews)} reviews, in full, with source links</span></div>
                  <button type="button" className="btn btn--primary" onClick={() => onOpen({ title: o.title, subtitle: o.customer_problem, base: { opportunity: o.opportunity_id }, initialSentiment: "Negative" })}>Read the comments →</button>
                </div>
                <SentimentBar row={sentRow(o)} height={10} />
                <OppDetail o={o} />
              </div>
            )}
          </article>
        );
      })}
    </div>
  );
}

const CMP_A = "#1d3fbf", CMP_B = "#e08a00";

function Compare({ items }: { items: Opportunity[] }) {
  const [a, setA] = useState(items[0].opportunity_id), [b, setB] = useState(items[1].opportunity_id);
  const A = items.find((o) => o.opportunity_id === a)!, B = items.find((o) => o.opportunity_id === b)!;
  // Number rows draw a bar so the bigger side can be seen at a glance; text rows are shown as they are.
  const nums: [string, (o: Opportunity) => number, (v: number) => string][] = [
    ["Priority score", (o) => score(o), (v) => `${v}`], ["Reviews", (o) => o.evidence.reviews, num], ["Share unhappy", (o) => o.evidence.negative_share_pct, (v) => pct(v)],
    ["Talk about settling or asking", (o) => o.evidence.talks_about_settling_pct, (v) => pct(v)], ["Say balances stay open", (o) => o.evidence.stays_open_pct, (v) => pct(v)],
    ["Evidence strength", (o) => Math.round(o.prioritisation.evidence_strength * 100), (v) => `${v}/100`],
  ];
  const texts: [string, (o: Opportunity) => string][] = [["Effort", (o) => o.pm_brief.effort], ["Evidence confidence", (o) => o.pm_brief.evidence_confidence], ["Next step", (o) => o.pm_brief.recommendation]];
  const sel = (v: string, set: (s: string) => void, label: string, color: string) => (
    <select className="sel cmp2__sel" style={{ borderColor: color, color }} value={v} onChange={(e) => set(e.target.value)} aria-label={label}>{items.map((o) => <option key={o.opportunity_id} value={o.opportunity_id}>{o.opportunity_id} · {o.title}</option>)}</select>
  );
  const side = (o: Opportunity, c: string) => <div className="cmp2__head" style={{ background: c }}><b>{o.opportunity_id}</b><span>{o.title}</span></div>;
  return (
    <Card title="Compare two problem areas" sub="Pick any two. The longer bar wins that row.">
      <div className="cmp__pick">{sel(a, setA, "Area A", CMP_A)}<span>vs</span>{sel(b, setB, "Area B", CMP_B)}</div>
      <div className="cmp2">
        <span />{side(A, CMP_A)}{side(B, CMP_B)}
        {nums.map(([k, f, fmt]) => {
          const x = f(A), y = f(B), mx = Math.max(x, y, 1);
          const cell = (v: number, other: number, c: string) => (
            <div className="cmp2__cell"><b style={{ color: v >= other ? c : undefined }}>{fmt(v)}</b><div className="cmp2__bar"><i style={{ width: `${(100 * v) / mx}%`, background: c, opacity: v >= other ? 1 : 0.4 }} /></div></div>
          );
          return <div className="cmp2__row" key={k}><span className="cmp2__label">{k}</span>{cell(x, y, CMP_A)}{cell(y, x, CMP_B)}</div>;
        })}
        {texts.map(([k, f]) => <div className="cmp2__row" key={k}><span className="cmp2__label">{k}</span><div className="cmp2__cell"><b>{f(A)}</b></div><div className="cmp2__cell"><b>{f(B)}</b></div></div>)}
      </div>
      <p className="gcard__sub">{score(A) === score(B) ? "Same priority score." : `${score(A) > score(B) ? A.title : B.title} has a priority score ${Math.abs(score(A) - score(B))} points higher.`}</p>
    </Card>
  );
}

export default function OpportunitiesSection({ onOpen }: { onOpen: (t: DrawerTarget) => void }) {
  const opps = useApi<Opportunity[]>("/opportunities");
  const [pick, setPick] = useState<string | null>(null);
  return (
    <Section id="opportunities" eyebrow="1 · What to fix first" title="Where to act first" lede="Nine opportunity areas, ranked: the problem, why it happens, what could help, why it should help expenses settle, and how we would know. These come from the public text only; they are starting points, not the chosen solution. Open one for the full brief and the real comments behind it.">
      <Async state={opps}>
        {(items) => (
          <>
            <Card title="How the priority score works" accent="violet" className="scorecard">
              <p className="gcard__sub">Every area gets a priority score from 0 to 100. A higher score means “look at this sooner”. The score goes up when:</p>
              <div className="explain">
                <span><i style={{ background: "var(--violet)" }} /><b>More people</b> mention it</span>
                <span><i style={{ background: "var(--neg)" }} /><b>More of them are unhappy</b> about it</span>
                <span><i style={{ background: "var(--blue)" }} />The <b>evidence is strong</b>: many reviews across several sources</span>
                <span><i style={{ background: "var(--amber)" }} />It is about <b>settling, owing, asking or reminding</b>, the heart of the metric</span>
                <span><i style={{ background: "var(--pink)" }} />The analyst judges the <b>impact on settling within 7 days</b> to be high (a hypothesis)</span>
              </div>
              <p className="gcard__sub">The coloured bar under each area shows which of these pushed its score up. The explanations marked “hypothesis” are product ideas, not proven findings.</p>
            </Card>
            <OpportunityList items={items} onOpen={onOpen} />
            <div className="grid2">
              <Card title="Big problems vs. closeness to the metric" sub="Further right = more of all reviews mention it. Higher = more of its reviews talk about settling, owing, asking or reminding. Click a bubble to jump to the list.">
                <BubbleChart items={items} selected={pick} onPick={(id) => { setPick(id); document.getElementById("opportunities")?.scrollIntoView({ behavior: "smooth" }); }} />
              </Card>
              <Compare items={items} />
            </div>
            <details className="more">
              <summary>See all areas in a table</summary>
              <div className="tablewrap"><table className="tbl tbl--pm"><thead><tr><th>#</th><th>Opportunity</th><th>PM call</th><th>Problem</th><th>What we would build</th><th>Why it should help expenses settle (hypothesis)</th><th>Evidence</th><th>Effort</th><th>Confidence</th></tr></thead>
                <tbody>{items.map((o) => (
                  <tr key={o.opportunity_id}><td>{o.priority_rank}</td><td><b>{o.title}</b><br /><small>score {score(o)} · {o.priority}</small></td><td>{o.pm_brief.recommendation}</td><td>{o.customer_problem}</td>
                    <td>{o.pm_brief.proposal.map((x) => x.title).join(" · ")}</td><td>{o.pm_brief.why_it_should_help_settling.split(". ")[0]}.</td>
                    <td>{num(o.evidence.reviews)} reviews · {pct(o.evidence.negative_share_pct)} negative · {pct(o.evidence.talks_about_settling_pct)} about settling or asking</td><td>{o.pm_brief.effort}</td><td>{o.pm_brief.evidence_confidence}</td></tr>))}</tbody></table></div>
            </details>
          </>
        )}
      </Async>
    </Section>
  );
}
