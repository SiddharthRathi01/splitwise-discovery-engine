import { Link, useSearchParams } from "react-router-dom";
import type { Overview, Question, Trust } from "../api/types";
import NotebookView from "../components/NotebookView";
import { Async, Chip, PageHero, Section } from "../components/ui";
import { useApi } from "../hooks/useApi";

const STRENGTH_TONE: Record<string, "pos" | "mix" | "neg"> = { strong: "pos", moderate: "mix", weak: "neg" };

interface Step { title: string; text: string; out: string; tone: string }

const WORD: Record<number, string> = { 1: "One", 2: "Two", 3: "Three", 4: "Four", 5: "Five", 6: "Six", 7: "Seven", 8: "Eight", 9: "Nine", 10: "Ten" };
const word = (n: number) => (n ? WORD[n] ?? String(n) : "…");

function steps(collected: number, kept: number, themes: number, opps: number): Step[] {
  return [
    { title: "Collect", text: "We gather what people have written in public about adding, splitting and settling shared expenses: Google Play reviews of the app, YouTube comments, Reddit threads and articles.", out: `${collected.toLocaleString("en-IN")} texts gathered`, tone: "violet" },
    { title: "Clean", text: "Duplicates, spam and off-topic texts are removed. Every text we keep must say something about adding, trusting, settling or chasing money, and must link back to its own page.", out: `${kept.toLocaleString("en-IN")} texts kept`, tone: "blue" },
    { title: "Read", text: "Each text is read for how the writer feels, the problem they raise, and, how fast their group settles. Where the words say it, that is Stated or Signalled; otherwise it is a labelled prediction (Inferred) from stars, tone and issues.", out: "Mood · Problem · Settling speed", tone: "pink" },
    { title: "Group", text: "Similar problems and unmet needs are grouped into themes, so recurring patterns stand out instead of isolated complaints.", out: `${word(themes)} themes`, tone: "amber" },
    { title: "Prioritise", text: "Opportunities are ranked by how many people face the problem, how much it affects them, how strong the evidence is and how close it is to the settling metric. Each comes with a plain product brief.", out: `${word(opps)} ranked opportunities`, tone: "green" },
    { title: "Prove", text: "Every finding links to the original texts and their source pages, so anyone can open and check them. The same evidence backs the answers to the nine discovery questions.", out: "Source-linked evidence", tone: "violet" },
  ];
}

export default function WorkflowPage() {
  const t = useApi<Trust>("/trust");
  const ov = useApi<Overview>("/overview");
  const qs = useApi<Question[]>("/questions");
  const collected = t.data?.funnel?.[0]?.n ?? 0;
  const kept = ov.data?.dataset.reviews_analysed ?? 0;
  const themes = useApi<unknown[]>("/themes").data?.length ?? 0;
  const opps = useApi<unknown[]>("/opportunities").data?.length ?? 0;
  const [params, setParams] = useSearchParams();
  const tab = params.get("tab") === "notebook" ? "notebook" : "engine";
  const pick = (t: "engine" | "notebook") => setParams(t === "engine" ? {} : { tab: t }, { replace: true });
  return (
    <>
      <PageHero eyebrow="The workflow" title={<>From scattered posts to <span className="gradient-text">clear opportunities</span></>}
        lede="Six simple steps turn thousands of public texts into a short list of what to look at first, with proof behind every point." />
      <div className="wtabs" role="tablist" aria-label="Workflow views">
        <button type="button" role="tab" aria-selected={tab === "engine"} className={`wtab ${tab === "engine" ? "is-on" : ""}`} onClick={() => pick("engine")}>
          <strong>Engine workflow</strong><small>How comments become decisions</small>
        </button>
        <button type="button" role="tab" aria-selected={tab === "notebook"} className={`wtab ${tab === "notebook" ? "is-on" : ""}`} onClick={() => pick("notebook")}>
          <strong>Colab notebook</strong><small>Run it yourself</small>
        </button>
      </div>

      {tab === "notebook" ? <NotebookView /> : (
      <>
      <Section id="steps" eyebrow="How it works" title="Six steps, from text to decision">
        <ol className="flow">
          {steps(collected, kept, themes, opps).map((s, i) => (
            <li key={s.title} className={`flow__step flow__step--${s.tone}`}>
              <span className="flow__no">{i + 1}</span>
              <h3>{s.title}</h3>
              <p>{s.text}</p>
              <span className="flow__out">{s.out}</span>
            </li>
          ))}
        </ol>
        <div className="flow__end">
          <strong>What the engine produces</strong>
          <span>{kept.toLocaleString("en-IN")} texts become:</span>
          <ul className="flow__list">
            <li>{word(themes)} major feedback themes</li>
            <li>Insights and unmet needs</li>
            <li>{word(opps)} ranked opportunity areas</li>
            <li>Answers to {word(qs.data?.length ?? 0).toLowerCase()} discovery questions</li>
            <li>Evidence-backed product briefs</li>
          </ul>
        </div>
      </Section>

      <Section id="questions" eyebrow="What you get" title="Nine questions, answered from the texts" lede="Open any question to see a short answer and the real texts behind it.">
        <Async state={qs}>
          {(items) => (
            <div className="qlist">
              {items.map((q) => (
                <Link key={q.question_id} to={`/ask?q=${q.question_id}`} className="qrow">
                  <span className="qrow__id">{q.question_id}</span>
                  <span className="qrow__text">{q.question}</span>
                  <Chip tone={STRENGTH_TONE[q.evidence_strength] ?? "plain"}>{q.evidence_strength} evidence</Chip>
                </Link>
              ))}
            </div>
          )}
        </Async>
      </Section>
      </>
      )}
    </>
  );
}
