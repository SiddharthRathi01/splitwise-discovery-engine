import { useState } from "react";
import type { Behaviour, BehaviourDetail, CompareGroup, SegmentSplit } from "../../api/types";
import { Donut } from "../../components/charts";
import { Async, Card, Chip, QuoteCard, Section } from "../../components/ui";
import { useApi } from "../../hooks/useApi";
import { THEME_SHORT, num, pct } from "../../utils/format";

const C_RETURN = "var(--pos)", C_NON = "var(--neg)", C_INS = "var(--slate)";

function Split({ r }: { r: SegmentSplit }) {
  return (
    <div className="segsplit__row" title={`${r.segment}: ${r.return_pct}% Settles quickly, ${r.non_return_pct}% Stays open, ${r.insufficient_pct}% Insufficient Evidence`}>
      <span>{r.segment}<small> n={num(r.n)}</small></span>
      <div className="sbar" style={{ height: 12 }}><span style={{ flex: r.return_pct, background: C_RETURN }} /><span style={{ flex: r.non_return_pct, background: C_NON }} /><span style={{ flex: r.insufficient_pct, background: C_INS }} /></div>
      <small>{pct(r.return_pct, 0)} / {pct(r.non_return_pct, 0)}</small>
    </div>
  );
}

function OwnWords({ slug, title, tone }: { slug: string; title: string; tone: "pos" | "neg" }) {
  const d = useApi<BehaviourDetail>(`/behaviour/classes/${slug}`);
  return (
    <Card title={title} accent={tone === "pos" ? "violet" : "amber"}>
      <Async state={d}>
        {(c) => {
          const by = Object.fromEntries(c.evidence_quotes.map((e) => [e.evidence_id, e]));
          const pick = (ids: string[] = [], k: number) => ids.slice(0, k).map((i) => by[i]).filter(Boolean);
          const stated = pick(c.representative_evidence_ids, 3);
          const reasons = Object.entries(c.signalled_reasons ?? {}).filter(([, v]) => v.evidence_ids.length).sort((a, b) => b[1].n - a[1].n).slice(0, 3);   // the three most common reasons, one comment each
          const per = Math.max(1, Math.floor(3 / Math.max(1, reasons.length)));
          const sig = reasons.map(([k, v]) => [k, v.n, pick(v.evidence_ids, per)] as const);
          return (
            <>
              <h4>About their own group <Chip tone="pos">{c.by_basis.Stated ?? 0}</Chip></h4>
              <div className="quotes">{stated.map((e) => <QuoteCard key={e.evidence_id} e={e} compact />)}</div>
              <h4>A general statement <Chip tone="blue">{num(c.by_basis.Signalled ?? 0)}</Chip></h4>
              <p className="gcard__sub">The three most common reasons, one comment each. Every comment is in the dataset.</p>
              {sig.map(([reason, n, qs]) => <div key={reason}><p className="gcard__sub">{reason} · {num(n)}</p><div className="quotes">{qs.map((e) => <QuoteCard key={e.evidence_id} e={e} compact />)}</div></div>)}
            </>
          );
        }}
      </Async>
    </Card>
  );
}

export default function BehaviourSection() {
  const b = useApi<Behaviour>("/behaviour");
  const [view, setView] = useState<"strong" | "all">("strong");
  return (
    <Section id="behaviour" eyebrow="3 · Settling speed" title="How fast do people say money gets settled?" lede="Every text is placed as Settles quickly or Stays open, and each label says how sure we are. Stated and Signalled labels come from what the writer says. Inferred labels are predictions from the star rating, the tone and the issues raised, so they are never High confidence. These are readings of reviews, not observed settlement rates.">
      <Async state={b}>
        {(d) => {
          const s = d.summary, cmp = d.comparison, g = (k: CompareGroup) => (view === "strong" ? (k === "return" ? "return_stated_signalled" : "non_return_stated_signalled") : k) as CompareGroup;
          return (
            <>
              <Card className="rr-card">
                <div className="rr-hero">
                  <div>
                    <div className="rr-big"><b>{pct(s.classified_pct, 1)}</b><span>of {num(s.classified + s.insufficient)} texts now have a settling-speed label. Only {num(s.read_n)} ({pct(s.read_pct, 1)}) say it outright; the rest are predictions. {pct(s.insufficient_pct, 1)} are Insufficient Evidence: no rating, tone or issue to go on.</span></div>
                    <div className="rr-split">
                      <div><span>Settles quickly</span><div className="hbar"><i style={{ width: `${s.return_pct}%`, background: C_RETURN }} /><span>{num(s.return)}</span></div><small>{pct(s.return_pct)}</small></div>
                      <div><span>Stays open</span><div className="hbar"><i style={{ width: `${s.non_return_pct}%`, background: C_NON }} /><span>{num(s.non_return)}</span></div><small>{pct(s.non_return_pct)}</small></div>
                      <div><span>Insufficient Evidence</span><div className="hbar"><i style={{ width: `${s.insufficient_pct}%`, background: C_INS }} /><span>{num(s.insufficient)}</span></div><small>{pct(s.insufficient_pct)}</small></div>
                    </div>
                  </div>
                  <div className="donutrow"><Donut size={180} parts={[{ label: "Settles quickly", value: s.return, color: C_RETURN }, { label: "Stays open", value: s.non_return, color: C_NON }, { label: "Insufficient Evidence", value: s.insufficient, color: C_INS }]} />
                    <ul className="classlist">{d.distribution.map((x) => <li key={x.class}><i style={{ background: x.class === "Settles quickly" ? C_RETURN : x.class === "Stays open" ? C_NON : C_INS }} /><div><b>{x.class}</b><small>{d.definitions[x.class]}</small></div></li>)}</ul></div>
                </div>
              </Card>

              <div className="grid3 grid3--fill">
                {(["Stated", "Signalled", "Inferred"] as const).map((k) => (
                  <Card key={k} title={`${k} · ${num(s.by_basis[k].n)}`} sub={`${pct(s.by_basis[k].pct_of_dataset)} of texts · ${k === "Stated" ? "High confidence" : k === "Signalled" ? "Medium confidence" : "Medium or Low confidence · a prediction"}`} accent={k === "Inferred" ? "amber" : undefined}>
                    <p className="gcard__sub">{d.basis_definitions[k]}</p>
                  </Card>
                ))}
              </div>

              <div className="grid2 grid2--fill2">
                <Card title="What the evidence says"><ul className="bullets">{d.patterns.map((p) => <li key={p}>{p}</li>)}</ul></Card>
                <Card title="What else these texts talk about" sub={`Share of each group's texts that raise each theme. ${num(cmp.groups[g("return")])} Settles quickly vs ${num(cmp.groups[g("non_return")])} Stays open. Very small groups: read these as what is mentioned, not as rates.`}>
                  <div className="pills" role="tablist" aria-label="Which reviews to compare">
                    <button type="button" className={`pill ${view === "strong" ? "is-on" : ""}`} onClick={() => setView("strong")}>Only what is said ({num(cmp.groups.all)})</button>
                    <button type="button" className={`pill ${view === "all" ? "is-on" : ""}`} onClick={() => setView("all")}>Including predictions</button>
                  </div>
                  <div className="legend"><span><i style={{ background: C_RETURN }} />Settles quickly</span><span><i style={{ background: C_NON }} />Stays open</span></div>
                  <div className="cmpgrid4">
                    {Object.keys(cmp.theme_prevalence_pct).map((t) => (
                      <div className="cmpgrid4__row" key={t}><span className="cmpgrid__label">{THEME_SHORT[t]}</span>
                        <div className="cmpgrid4__bars">
                          {(["return", "non_return"] as const).map((k) => <div key={k} className="hbar"><i style={{ width: `${Math.min(100, cmp.theme_prevalence_pct[t][g(k)])}%`, background: k === "return" ? C_RETURN : C_NON }} /><span>{pct(cmp.theme_prevalence_pct[t][g(k)], 0)}</span></div>)}
                        </div></div>))}
                  </div>
                </Card>
              </div>

              <div className="grid2 grid2--fill2">
                <Card title="What shows up where balances stay open" sub="Topics far more common in Stays open texts than in Settles quickly texts.">
                  <div className="cmpgrid4">{cmp.top_leaving_drivers.map((x) => (
                    <div className="cmpgrid4__row" key={x.code}><span className="cmpgrid__label">{x.issue}</span><div className="cmpgrid4__bars">
                      <div className="hbar"><i style={{ width: `${Math.min(100, x.non_return_pct * 2)}%`, background: C_NON }} /><span>{pct(x.non_return_pct, 0)} of Stays open</span></div>
                      <div className="hbar"><i style={{ width: `${Math.min(100, x.return_pct * 2)}%`, background: C_RETURN }} /><span>{pct(x.return_pct, 0)} of Settles quickly</span></div></div></div>))}</div>
                </Card>
                <Card title="What shows up where money settles quickly" sub="Topics far more common in Settles quickly texts than in Stays open texts.">
                  <div className="cmpgrid4">{cmp.top_staying_drivers.map((x) => (
                    <div className="cmpgrid4__row" key={x.code}><span className="cmpgrid__label">{x.issue}</span><div className="cmpgrid4__bars">
                      <div className="hbar"><i style={{ width: `${Math.min(100, x.return_pct)}%`, background: C_RETURN }} /><span>{pct(x.return_pct, 0)} of Settles quickly</span></div>
                      <div className="hbar"><i style={{ width: `${Math.min(100, x.non_return_pct)}%`, background: C_NON }} /><span>{pct(x.non_return_pct, 0)} of Stays open</span></div></div></div>))}</div>
                </Card>
              </div>

              <div className="grid3 grid3--lead grid3--fill">
                {([["By group type", cmp.return_share_by_segment.group_type], ["By source", cmp.return_share_by_segment.source], ["By how people pay", cmp.return_share_by_segment.settle_method]] as const).map(([title, rows]) => (
                  <Card key={title} title={title} sub="Share of each group's texts labelled Settles quickly or Stays open. Mostly predictions, so read it as how the reviews lean.">
                    <div className="legend"><span><i style={{ background: C_RETURN }} />Settles quickly</span><span><i style={{ background: C_NON }} />Stays open</span><span><i style={{ background: C_INS }} />Insufficient Evidence</span></div>
                    <div className="segsplit">{rows.map((r) => <Split key={r.segment} r={r} />)}</div>
                  </Card>
                ))}
              </div>

              <div className="grid2">
                <OwnWords slug="settles-quickly" title="In their own words: money settles quickly" tone="pos" />
                <OwnWords slug="stays-open" title="In their own words: balances stay open" tone="neg" />
              </div>
            </>
          );
        }}
      </Async>
    </Section>
  );
}
