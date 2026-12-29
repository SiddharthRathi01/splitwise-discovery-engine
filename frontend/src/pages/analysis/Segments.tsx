import { useState } from "react";
import type { Segment } from "../../api/types";
import { HeatGrid } from "../../components/charts";
import { Async, Card, Chip, QuoteCard, Section } from "../../components/ui";
import { useApi } from "../../hooks/useApi";
import { THEME_SHORT, num } from "../../utils/format";

const COL_LABEL: Record<string, string> = { T1: "Adding", T2: "Balance trust", T3: "Settling up", T4: "Chasing", T5: "What works" };
const COLS = Object.keys(THEME_SHORT).map((k) => ({ key: k, label: COL_LABEL[k] ?? THEME_SHORT[k] }));

function Heat({ dimension, min }: { dimension: string; min: number }) {
  const s = useApi<Segment[]>(`/segments/${dimension}`, { min_n: min, page_size: 40 });
  return (
    <Async state={s}>
      {(items) => {
        const rows = items.filter((x) => !x.segment_id.endsWith("STATED") && !x.name.startsWith("(No")).sort((a, b) => (b.n ?? 0) - (a.n ?? 0));
        return (
          <>
            <HeatGrid rows={rows.map((r) => ({ key: r.segment_id, label: r.name, n: r.n ?? 0 }))} cols={COLS} cell={(r, c) => rows.find((x) => x.segment_id === r)!.theme_prevalence[c].pct} />
            <ul className="bullets bullets--tight">{rows.slice(0, 6).map((r) => <li key={r.segment_id}><b>{r.name}</b> (n={num(r.n ?? 0)}{r.small_sample ? ", small sample" : ""}): {r.important_difference}.</li>)}</ul>
          </>
        );
      }}
    </Async>
  );
}

function Vetted({ dimension, title, lede }: { dimension: string; title: string; lede: string }) {
  const s = useApi<Segment[]>(`/segments/${dimension}`, { page_size: 40 });
  const [open, setOpen] = useState<string | null>(null);
  const detail = useApi<Segment>(open ? `/segments/${dimension}/${open}` : null);
  return (
    <Card title={title} sub={lede}>
      <Async state={s}>
        {(items) => (
          <div className="vet vet--cols">
            {items.map((x) => (
              <div key={x.segment_id}>
                <button type="button" className={`vet__row ${open === x.segment_id ? "is-open" : ""}`} onClick={() => setOpen(open === x.segment_id ? null : x.segment_id)} aria-expanded={open === x.segment_id}>
                  <span>{x.name}</span><Chip>{x.n_vetted_examples} examples</Chip>
                </button>
                {open === x.segment_id && (
                  <div className="vet__body"><Async state={detail}>{(d) => <div className="quotes">{(d.evidence_quotes ?? []).slice(0, 3).map((e) => <QuoteCard key={e.evidence_id} e={e} compact />)}</div>}</Async></div>
                )}
              </div>
            ))}
          </div>
        )}
      </Async>
    </Card>
  );
}

export default function SegmentsSection() {
  return (
    <Section id="segments" eyebrow="5 · Who differs" title="How do the patterns differ by group type, how people pay, expense type and group size?" lede="Heat cells show the share of each group's texts that raise a theme. Group type and payment method are keyword tags from the text, not profile fields, and many texts name neither. Roles, what people say outside the app, and why people add expenses are stated in only a few dozen texts, so those are shown as hand-picked examples, not percentages.">
      <div className="grid2">
        <div className="stack">
          <Card title="By group type (at least 30 texts)"><Heat dimension="group_type" min={30} /></Card>
          <Card title="By kind of expense (at least 30 texts)"><Heat dimension="expense_type" min={30} /></Card>
        </div>
        <div className="stack">
          <Card title="By how people pay (at least 8 texts)"><Heat dimension="settle_method" min={8} /></Card>
          <Card title="By group size (at least 30 texts)"><Heat dimension="group_size" min={30} /></Card>
        </div>
      </div>
      <div className="stack2">
        <Vetted dimension="roles" title="Who pays first and who settles last: examples" lede="Open a row to read the texts. These are vetted examples, not prevalence." />
        <Vetted dimension="outside_talk" title="What people say to each other outside the app: examples" lede="How people ask, joke, avoid or agree about money owed, in their own words." />
      </div>
      <Vetted dimension="why_add" title="Why people add expenses and what they expect next: examples" lede="What people say they want from a shared record: who owes what, proof, fairness, no arguments." />
    </Section>
  );
}
