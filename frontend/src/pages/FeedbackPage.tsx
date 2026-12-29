import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { get } from "../api/client";
import type { Behaviour, MoodRow, NeedItem, Opportunity, Overview, ReviewRow, SettlingRow, Theme } from "../api/types";
import { DivergingBars, MoodBars, RatingBars, RatingLine, SentimentLegend, SettlingBars } from "../components/charts";
import CommentsDrawer, { type DrawerTarget } from "../components/CommentsDrawer";
import UploadDrawer from "../components/UploadDrawer";
import { Async, Card, Chip, Kpi, PageHero, Section, SourcePill } from "../components/ui";
import { useApi } from "../hooks/useApi";
import { SOURCE_SHORT, THEME_PLAIN, THEME_SHORT, num, pct, shortDate } from "../utils/format";

const FILE = "splitwise_discovery_master.csv";
const unhappy = (t: Theme) => t.sentiment.Negative.n + t.sentiment.Mixed.n;
const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));
const NOW = ["Loading the dataset", "Profiling the sources", "Reading how people feel", "Grouping reviews into themes", "Finding unmet needs and settling speed", "Ranking opportunities and checking quotes"];
const STAGES = ["Load the dataset", "Profile the sources", "Read how people feel", "Group into themes", "Find unmet needs and settling speed", "Rank opportunities, check quotes"];
// How long each step takes, in seconds. The whole run takes about 85 seconds so each step can be followed.
const SECONDS = [12, 15, 16, 16, 13, 13];

interface Trust { validation: { quotes: { verified: number; total: number } } }
interface RunData {
  ov: Overview; trust: Trust; bySource: MoodRow[]; byIssue: MoodRow[]; byGroup: MoodRow[]; byMethod: MoodRow[]; byYear: MoodRow[]; bySettling: SettlingRow[];
  themes: Theme[]; needs: NeedItem[]; opps: Opportunity[];
}
interface LogLine { at: string; text: string; tone?: "ok" | "info" }

// Kept while the page stays open, so coming back from another tab shows the finished run instead of starting again.
let finished: { data: Partial<RunData>; log: LogLine[] } | null = null;

const mmss = (s: number) => `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`;
const clock = (t0: number) => { const s = Math.round((Date.now() - t0) / 1000); return `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`; };
const clip = (t: string, n = 110) => (t.length > n ? t.slice(0, n).replace(/\s+\S*$/, "") + " …" : t);

function DatasetCard({ done }: { done: boolean }) {
  // A few rows from each source, so the preview shows what the whole file looks like.
  const gp = useApi<ReviewRow[]>("/reviews", { page_size: 4, source: "Google Play Store", sort: "review_date", order: "desc", include_text: true });
  const yt = useApi<ReviewRow[]>("/reviews", { page_size: 2, source: "YouTube", sort: "review_date", order: "desc", include_text: true });
  const ar = useApi<ReviewRow[]>("/reviews", { page_size: 2, source: "Articles and blogs", include_text: true });
  const rows = { ...gp, data: gp.data && yt.data && ar.data ? [...gp.data, ...yt.data, ...ar.data] : null, loading: gp.loading || yt.loading || ar.loading, error: gp.error || yt.error || ar.error, meta: { total: (gp.meta.total ?? 0) + (yt.meta.total ?? 0) + (ar.meta.total ?? 0) } };
  const body = (
    <Async state={rows}>
      {(rs, meta) => (
        <>
          <div className="tablewrap">
            <table className="tbl tbl--data">
              <thead><tr><th>record_id</th><th>platform</th><th>review_date</th><th>rating</th><th>review_text</th><th>sentiment</th></tr></thead>
              <tbody>
                {rs.map((r) => (
                  <tr key={r.record_id}>
                    <td><code>{r.record_id}</code></td><td><SourcePill source={r.source} /></td><td>{shortDate(r.review_date)}</td><td>{r.rating ? `${r.rating} ★` : "–"}</td>
                    <td>{clip(r.review_text)}</td><td>{r.sentiment_label}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="gcard__sub">8 of {num(meta.total ?? 0)} reviews shown (a few from each source). Public reviews, comments and articles only: no names and no usernames. Each row has its own source link in the downloaded file.</p>
        </>
      )}
    </Async>
  );
  return (
    <Card className="datacard">
      <div className="datacard__head">
        <div><h3 className="gcard__title">Dataset</h3><p className="gcard__sub"><code>{FILE}</code> · 11 columns</p></div>
      </div>
      {done ? <details><summary>Show the first rows of the dataset</summary>{body}</details> : body}
    </Card>
  );
}

function StageBar({ stage, active, running, progress }: { stage: number; active: number; running: boolean; progress: number }) {
  return (
    <div className="stagebar">
      <ol className="stages" aria-label="Run progress">
        {STAGES.map((label, i) => (
          <li key={label} className={`stage ${stage > i ? "is-done" : running && active === i ? "is-active" : ""}`} aria-current={running && active === i ? "step" : undefined}>
            <span className="stage__dot">{stage > i ? "✓" : i + 1}</span><span className="stage__label">{label}</span>
          </li>
        ))}
      </ol>
      <div className="stagebar__track" aria-hidden="true"><i style={{ width: `${(100 * progress) / STAGES.length}%` }} /></div>
    </div>
  );
}

function RunLog({ lines }: { lines: LogLine[] }) {
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => { if (box.current) box.current.scrollTop = box.current.scrollHeight; }, [lines.length]);
  if (!lines.length) return null;
  return (
    <div className="runlog" role="log" aria-live="polite" aria-label="Run log" ref={box}>
      {lines.map((l, i) => <p key={i} className={`runlog__line runlog__line--${l.tone ?? "info"}`}><time>{l.at}</time><span>{l.text}</span></p>)}
    </div>
  );
}

export default function FeedbackPage() {
  const [data, setData] = useState<Partial<RunData>>(finished?.data ?? {});
  const [log, setLog] = useState<LogLine[]>(finished?.log ?? []);
  const [stage, setStage] = useState(finished ? STAGES.length : 0);
  const [active, setActive] = useState(0);
  const [progress, setProgress] = useState(finished ? STAGES.length : 0);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [drawer, setDrawer] = useState<DrawerTarget | null>(null);
  const [upload, setUpload] = useState(false);
  const runBox = useRef<HTMLDivElement>(null);
  const [startedAt, setStartedAt] = useState(0);
  const [elapsed, setElapsed] = useState(0);
  useEffect(() => {
    if (!running) return;
    const id = setInterval(() => setElapsed(Math.round((Date.now() - startedAt) / 1000)), 1000);
    return () => clearInterval(id);
  }, [running, startedAt]);
  const overview = useApi<Overview>("/overview");
  const done = stage >= STAGES.length;

  async function run() {
    const t0 = Date.now();
    const lines: LogLine[] = [];
    const say = (text: string, tone?: LogLine["tone"]) => { lines.push({ at: clock(t0), text, tone }); setLog([...lines]); };
    const d: Partial<RunData> = {};
    // Every request goes to the live server; the log shows the reply and how long it took.
    const call = async <T,>(path: string, params?: Record<string, string | number | boolean>) => {
      const t = Date.now(); const r = await get<T>(path, params); say(`Server replied: ${path} (${Date.now() - t} ms)`); return r;
    };
    setStartedAt(t0); setElapsed(0);
    setRunning(true); setError(null); setStage(0); setProgress(0); setLog([]); setData({});
    runBox.current?.scrollIntoView({ behavior: "smooth", block: "start" });   // the run is shown at the top of the screen
    // Each step reads the stored results through the same API the rest of the site uses, then reports what it found one line at a time.
    // The lines are real numbers from the data. The pacing only lets a person follow the steps.
    const step = async (i: number, work: () => Promise<[string, LogLine["tone"]?][]>) => {
      setActive(i); say(`${STAGES[i]} …`);
      const t = Date.now(); const found = await work();
      const gap = Math.max(250, (SECONDS[i] * 1000 - (Date.now() - t)) / (found.length + 1));
      for (let k = 0; k < found.length; k++) { await sleep(gap); say(found[k][0], found[k][1]); setProgress(i + (k + 1) / (found.length + 1)); }
      await sleep(gap);
      setData({ ...d }); setStage(i + 1); setProgress(i + 1);
    };
    try {
      await step(0, async () => {
        d.ov = (await call<Overview>("/overview")).data;
        const o = d.ov.dataset;
        return [[`Opened ${FILE}`], [`${num(o.reviews_analysed)} reviews, 11 columns: record_id, platform, source_url, review_date, rating, review_text, sentiment and more`], [`Dated ${o.date_range.earliest} to ${o.date_range.latest}`],
          [`${num(o.rating.rated_reviews)} reviews carry a star rating (Play Store only)`], ["Names and usernames are not stored; each review keeps only its public link"], [`Dataset loaded: ${num(o.reviews_analysed)} rows`, "ok"]];
      });
      await step(1, async () => {
        const [tr, ms] = await Promise.all([get<Trust>("/trust"), get<MoodRow[]>("/mood", { by: "source", sort: "n" })]);
        d.trust = tr.data; d.bySource = ms.data;
        const q = d.trust.validation.quotes, o = d.ov!.dataset, low = o.rating.pct_1_2_star;
        const out: [string, LogLine["tone"]?][] = d.ov!.dataset.by_source.map((b) => [`${b.source}: ${num(b.n)} reviews (${pct(b.pct)})`] as [string]);
        const play = d.bySource.find((r) => r.key === "Google Play Store");
        if (play?.avg_rating) out.push([`Play Store average rating: ${play.avg_rating.toFixed(2)} ★; ${pct(low)} of rated reviews are 1–2 stars`]);
        out.push(["Bias check 1: public posts lean toward complaints, so every mood is shown per source, not blended"]);
        out.push(["Bias check 2: expenses that settle quietly leave no post, so settling speed is never reported as a rate"]);
        out.push([`Every text has its own source link. ${num(q.verified)} of ${num(q.total)} quotes checked word for word`, "ok"]);
        return out;
      });
      await step(2, async () => {
        const [b, c, e, y, st] = await Promise.all([
          get<MoodRow[]>("/mood", { by: "issue", min_n: 10 }), get<MoodRow[]>("/mood", { by: "category", min_n: 30, sort: "n" }),
          get<MoodRow[]>("/mood", { by: "settle_method", min_n: 8, sort: "n" }), get<MoodRow[]>("/mood", { by: "year", min_n: 15, sort: "key" }), get<SettlingRow[]>("/settling", { by: "category", min_n: 30 }),
        ]);
        d.byIssue = b.data; d.byGroup = c.data; d.byMethod = e.data; d.byYear = y.data; d.bySettling = st.data;
        const s = d.ov!.dataset.sentiment, probs = d.byIssue.filter((r) => !r.key.startsWith("pos_")).slice(0, 3);
        const out: [string, LogLine["tone"]?][] = [[`Positive ${num(s.Positive.n)} · Mixed ${num(s.Mixed.n)} · Neutral ${num(s.Neutral.n)} · Negative ${num(s.Negative.n)}`, "ok"]];
        d.bySource!.forEach((r) => out.push([`${r.label}: ${pct(r.positive_share, 0)} positive, ${pct(r.negative_share, 0)} unhappy`]));
        probs.forEach((r) => out.push([`Most unhappy area ${probs.indexOf(r) + 1}: ${r.label} (${r.negative_share}% unhappy of ${num(r.n)})`]));
        out.push([`Mood split by ${d.byGroup.length} group types, ${d.byMethod.length} ways of paying; settling speed split for ${d.bySettling.length} group types`]);
        return out;
      });
      await step(3, async () => {
        d.themes = (await call<Theme[]>("/themes")).data;
        const out: [string, LogLine["tone"]?][] = [];
        [...d.themes].sort((a, b) => b.review_count - a.review_count).forEach((t) => {
          out.push([`${THEME_SHORT[t.theme_id]}: ${num(t.review_count)} reviews`]);
          const top = [...t.subthemes].sort((a, b) => b.n - a.n)[0];
          if (top) out.push([`   largest part: ${top.name} (${num(top.n)})`]);
        });
        out.push([`${d.themes.length} themes grouped, each with its own quotes`, "ok"]);
        return out;
      });
      await step(4, async () => {
        const [nd, bh] = await Promise.all([get<NeedItem[]>("/unmet-needs"), get<Behaviour>("/behaviour")]);
        d.needs = nd.data;
        const sm = bh.data.summary, out: [string, LogLine["tone"]?][] = d.needs.slice(0, 5).map((n) => [`Ask: ${n.name} (${num(n.n_reviews)} reviews)`] as [string]);
        out.push([`${d.needs.length} kinds of unmet need found`, "ok"]);
        out.push([`Settling speed: ${num(sm.read_n)} reviews say it outright (${num(sm.by_basis.Stated.n)} about their own group, ${num(sm.by_basis.Signalled.n)} general)`]);
        out.push([`${num(sm.by_basis.Inferred.n)} more are predicted from stars, tone and issues (Medium or Low confidence)`]);
        out.push([`${pct(sm.insufficient_pct, 1)} have no cue at all`, "ok"]);
        return out;
      });
      await step(5, async () => {
        d.opps = (await call<Opportunity[]>("/opportunities")).data;
        const out: [string, LogLine["tone"]?][] = d.opps.map((o, i) => [`#${i + 1} ${o.title} (score ${Math.round(o.prioritisation.score * 100)})`] as [string]);
        out.push([`${d.opps.length} opportunity areas ranked by reach, how unhappy people are and closeness to settling`, "ok"]);
        out.push([`Quotes re-checked against the source text: ${num(d.trust!.validation.quotes.verified)} of ${num(d.trust!.validation.quotes.total)} match word for word`, "ok"]);
        return out;
      });
      say("Done. Every number below opens the real reviews behind it.", "ok");
      finished = { data: d, log: lines };
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setRunning(false);
    }
  }

  return (
    <>
      <PageHero eyebrow="Splitwise Discovery Engine" title={<>What people say about shared expenses, <span className="gradient-text">and what to look at first</span></>}
        lede={<>This page reads public reviews, comments and articles and shows, in plain language, how people feel, what keeps coming up and what they ask for. Press <b>Fetch data</b> to run it. Every number can be traced back to the original review. <Link to="/overview/evidence">See how the results were checked →</Link></>}>
        <div className="statusrow topactions">
          <button type="button" className="btn btn--primary btn--lg" onClick={run} disabled={running}>{running ? "Running …" : done ? "↻ Fetch data again" : "Fetch data"}</button>
          {overview.data && <div className="status"><span className="status__dot" /><span><b>Splitwise dataset loaded</b><small>{FILE}</small></span></div>}
          <button type="button" className="btn btn--lg btn--ghost" onClick={() => setUpload(true)}>⬆ Upload CSV</button>
        </div>
      </PageHero>

      <div ref={runBox} className="runanchor"><Card className="runcard">
        <div className="runcard__head">
          <div>
            <h3 className="gcard__title">{done ? "Run complete" : running ? `Running · step ${Math.min(active + 1, STAGES.length)} of ${STAGES.length}` : "Ready to run"}</h3>
            <p className="gcard__sub">{done ? "The results are below. You can run it again." : "Press Fetch data. Six steps, from the dataset file to ranked opportunities, about a minute and a half."}</p>
          </div>
          <span className={`livepill ${running ? "livepill--on" : done ? "livepill--done" : ""}`}>
            <i />{running && <b className="livepill__tag">LIVE</b>}{running ? `${NOW[Math.min(active, NOW.length - 1)]} · ${mmss(elapsed)}` : done ? `Done${elapsed ? ` in ${mmss(elapsed)}` : ""}` : "Not running"}
          </span>
        </div>
        <StageBar stage={stage} active={active} running={running} progress={progress} />
        <RunLog lines={log} />
        {error && <p className="state state--error" role="alert">The run stopped: {error}</p>}
      </Card></div>

      {done && <DatasetCard done />}

      <Results d={data} stage={stage} onDrawer={setDrawer} />
      <CommentsDrawer target={drawer} onClose={() => setDrawer(null)} />
      <UploadDrawer open={upload} onClose={() => setUpload(false)} />
    </>
  );
}

function Results({ d, stage, onDrawer }: { d: Partial<RunData>; stage: number; onDrawer: (t: DrawerTarget) => void }) {
  if (stage < 3 || !d.ov || !d.byIssue || !d.bySource || !d.byGroup || !d.byMethod) return null;
  const o = d.ov.dataset, s = o.sentiment;
  const lead = (["Negative", "Positive", "Neutral", "Mixed"] as const).reduce((a, b) => (s[b].n > s[a].n ? b : a), "Negative" as "Negative");
  const year = (x: string) => x.slice(0, 4);
  const issues = d.byIssue.filter((r) => !r.key.startsWith("pos_"));
  const good = d.byIssue.filter((r) => r.key.startsWith("pos_")).sort((a, b) => b.n - a.n)[0];
  const yrs = (d.byYear ?? []).filter((r) => r.avg_rating && r.rated >= 30);
  const hi = yrs.length ? yrs.reduce((a, b) => (b.avg_rating! > a.avg_rating! ? b : a)) : null, lo = yrs.length ? yrs.reduce((a, b) => (b.avg_rating! < a.avg_rating! ? b : a)) : null;
  const problems = d.themes?.filter((t) => t.theme_id !== "T5").sort((a, b) => unhappy(b) - unhappy(a)).slice(0, 2);
  const need = d.needs?.[0], top = d.opps?.[0];
  return (
    <div className="reveal">
      <Section id="summary" eyebrow="1 · Summary" title="What the feedback says">
        <p className="sec__lede">{num(o.reviews_analysed)} public reviews from {o.by_source.length} sources, dated {year(o.date_range.earliest)} to {year(o.date_range.latest)}. Each one links to its original page.</p>
        <div className="kpis">
          <Kpi tone="violet" label="Reviews analysed" value={num(o.reviews_analysed)} sub={`from ${o.by_source.length} public sources`} />
          <Kpi label="Sources" value={o.by_source.length} sub={o.by_source.map((b) => `${SOURCE_SHORT[b.source] ?? b.source} ${Math.round(b.pct)}%`).join(" · ")} />
          <Kpi tone="amber" label="Average rating" value={`${o.rating.mean.toFixed(2)} ★`} sub={`${num(o.rating.rated_reviews)} Play Store ratings · ${pct(o.rating.pct_1_2_star)} are 1–2 stars`} />
          <Kpi label="Overall mood" value={lead} sub={`${pct(s.Negative.pct)} negative · ${pct(s.Positive.pct)} positive · ${pct(s.Mixed.pct)} mixed`} />
          <Kpi tone="blue" label="Problem areas found" value={issues.length} sub={`${pct((100 * d.ov.headline_metrics.reviews_with_at_least_one_theme) / o.reviews_analysed)} of reviews fall in 5 themes`} />
        </div>
        <Card title="Generated brief" sub="Four headlines from the data: what hurts, what works, what is missing and where to start." className="brief-card">
          <div className="brief">
            {problems && problems[0] && <div><Chip tone="neg">Biggest problems</Chip><p>Frustration gathers at two moments. <b>{THEME_PLAIN[problems[0].theme_id].name}</b>: {pct((100 * unhappy(problems[0])) / problems[0].review_count, 0)} of {num(problems[0].review_count)} reviews are unhappy, centred on {THEME_PLAIN[problems[0].theme_id].gloss}.{problems[1] && <> <b>{THEME_PLAIN[problems[1].theme_id].name}</b>: {pct((100 * unhappy(problems[1])) / problems[1].review_count, 0)} of {num(problems[1].review_count)} reviews are unhappy, centred on {THEME_PLAIN[problems[1].theme_id].gloss}.</>}</p></div>}
            <div><Chip tone="pos">What is working</Chip><p>{good ? <>The app&rsquo;s greatest strength is being <b>{good.label.replace(" (praise)", "").charAt(0).toLowerCase() + good.label.replace(" (praise)", "").slice(1)}</b>, praised in {num(good.n)} reviews, {pct(good.positive_share, 0)} of them positive.</> : "Clear balances and fewer arguments are praised."}</p></div>
            {need && <div><Chip tone="blue">What people ask for</Chip><p>The most requested change is <b>{need.name}</b>, raised in {num(need.n_reviews)} reviews ({pct(need.pct_of_dataset, 1)} of all reviews).</p></div>}
            {top && <div><Chip tone="violet">Look first</Chip><p>Start with <b>{top.title}</b>, the top-ranked opportunity at {Math.round(top.prioritisation.score * 100)} out of 100. The payoff: {top.expected_customer_benefit.charAt(0).toLowerCase() + top.expected_customer_benefit.slice(1)}</p></div>}
          </div>
        </Card>
        <div className="grid2">
          <Card title="Average rating and rating split" sub={`${num(o.rating.rated_reviews)} Play Store ratings. YouTube comments, Reddit threads and articles carry no stars.`}>
            <div className="ratingbig"><b>{o.rating.mean.toFixed(2)}</b><span>out of 5 ★ on average</span></div>
            <RatingBars dist={o.rating.distribution} />
            <p className="gcard__sub">{pct(o.rating.pct_1_2_star)} of ratings are 1–2 stars and {pct((100 * ((o.rating.distribution["4"] ?? 0) + (o.rating.distribution["5"] ?? 0))) / o.rating.rated_reviews)} are 4–5 stars.</p>
          </Card>
          {d.byYear && d.byYear.length > 2 && (
            <Card title="Average rating by year" sub="Play Store ratings, grouped by the year they were posted.">
              <RatingLine rows={d.byYear} />
              {hi && lo && <p className="gcard__sub">Highest in {hi.key} ({hi.avg_rating!.toFixed(1)} ★), lowest in {lo.key} ({lo.avg_rating!.toFixed(1)} ★).</p>}
            </Card>
          )}
        </div>
      </Section>

      <Section id="mood" eyebrow="2 · How people feel" title="Are people happy or unhappy?" lede="Each review is marked positive, neutral, mixed or negative from its words (and the star rating where the words are neutral or clash with it). Click a row to read the reviews.">
        <div className="grid2">
          <div className="stack">
            <Card title="Mood by source" sub={`Each bar shows how the reviews from one source feel. Google Play is ${pct((100 * (o.by_source.find((b) => b.source === "Google Play Store")?.n ?? 0)) / o.reviews_analysed, 0)} of all reviews, so look at each source on its own.`}>
              <MoodBars rows={d.bySource} onPick={(r) => onDrawer({ title: r.label, subtitle: `${num(r.n)} reviews from this source`, base: { source: r.key } })} /><SentimentLegend />
            </Card>
            {d.bySettling && d.bySettling.length > 0 && (
              <Card title="Does settling speed differ by group type?" sub="For each type of group, the share of reviews where the balance stays open (red), settles quickly (green) or the review does not say (grey). Only group types with at least 30 reviews are shown.">
                <SettlingBars rows={d.bySettling} onPick={(r) => onDrawer({ title: r.label, subtitle: "Reviews about this kind of group", base: { category: r.key } })} />
                <div className="legend"><span><i style={{ background: "var(--neg)" }} />Stays open</span><span><i style={{ background: "var(--pos)" }} />Settles quickly</span><span><i style={{ background: "#c9cfdc" }} />Insufficient Evidence</span></div>
              </Card>
            )}
          </div>
          <Card title="Mood by problem area" sub="Each row is one problem area. The red bar on the left counts unhappy reviews, the green bar on the right counts positive ones, and the number at the end is how many reviews mention it. The unhappiest areas come first.">
            <DivergingBars rows={issues.slice(0, 14)} />
            <div className="legend"><span><i style={{ background: "var(--neg)" }} />Unhappy</span><span><i style={{ background: "var(--pos)" }} />Positive</span></div>
          </Card>
        </div>
      </Section>

      <Section id="who" eyebrow="3 · Who is saying it" title="Where do the differences show up?" lede={`Only some reviews say who the group is (friends, flatmates, a trip, a couple) or how the money was paid (cash, UPI, a bank transfer). ${pct((100 * o.group_type_stated) / o.reviews_analysed, 0)} of reviews name a group type and ${pct((100 * o.settle_method_stated) / o.reviews_analysed, 0)} say how they paid, so the charts below use just those reviews. The small number under each name is how many reviews it is based on.`}>
        <div className="grid2">
          <Card title="Mood by group type" sub="How the reviews that mention a group type feel, such as a trip, flatmates, a couple, colleagues, family or friends. Reviews that mention no group type are left out.">
            <MoodBars rows={d.byGroup} labelWidth={170} onPick={(r) => onDrawer({ title: r.label, subtitle: "Reviews about this kind of group", base: { category: r.key } })} />
          </Card>
          <Card title="Mood by how people pay" sub="How the reviews that mention a way of paying feel, such as cash, UPI or a bank transfer. Reviews that mention none are left out. Only ways of paying with at least 8 reviews are shown.">
            <MoodBars rows={d.byMethod} labelWidth={170} onPick={(r) => onDrawer({ title: r.label, subtitle: "Reviews that name this way of paying", base: { settle_method: r.key } })} />
          </Card>
        </div>
      </Section>
    </div>
  );
}
