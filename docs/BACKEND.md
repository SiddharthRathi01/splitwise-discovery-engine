# Splitwise Discovery Engine: backend and analysis

Product analysed: **Splitwise**. Target metric: % of shared expenses fully settled within 7 days of being added.
This document covers the precomputed analysis (`analysis/`), the API (`backend/api/`), the live LLM features (Upload CSV, Ask, golden set) and the tests.

## 1. How the analysis was produced (read this first)

* **Input:** `output/splitwise_discovery_master.csv`, 2,837 public items in 11 columns: Google Play 2,413, Reddit 179, YouTube 156, articles 89. Items without a page of their own, and off-topic or out-of-scope items, were removed before analysis.
  The collection and cleaning counts are in the `funnel` section of `analysis/trust.json`.
* **Method:** deterministic **phrase rules** (`scripts/sw_codes.py`) applied to the text, then the matched items were **read and curated by hand** (`scripts/sw_curated.py`): settling-speed readings, who pays first and who settles last,
  what people say outside the app, and why people add expenses use hand-vetted item lists. All counts are computed in code and every quote is verified to appear word for word in its source text.
* **No LLM produced these results.** Cloudflare Workers AI (section 8) powers the live features only: analysing an uploaded CSV, writing Ask answers, and evaluating a golden set.
* Themes are multi-label: an item counts once in each theme it touches, so theme counts overlap and must not be added.
* **Settling speed** has three classes: *Settles quickly*, *Stays open*, *Insufficient Evidence*. Each reading has a *basis*: `Stated` (the writer says it about their own group), `Signalled` (said in general terms)
  or `Inferred` (a prediction from stars, tone and issues, never rated High). 139 items are Stated or Signalled (99 stays open, 40 settles quickly); 92.5% of all items receive a class.
* **Reddit:** 13 public threads were saved by hand (no usernames kept); 278 pieces were read and 179 kept. Links point to the thread, not to a single comment.

Rebuild (never edits the master), in this order:

```
python scripts/sw_tag.py            # phrase rules -> tagged data
python scripts/build_splitwise.py   # -> analysis/*.json (also builds analysis/trust.json)
python scripts/build_ask_ready.py   # optional: prepares the answers to the nine questions (uses Cloudflare neurons)
```

Restart the API after any rebuild. To add hand-saved Reddit threads: `python scripts/reddit_import.py "<folder>"`.

## 2. Precomputed files (`analysis/`), the source of truth

| File | Content | Stable IDs |
|---|---|---|
| `overview.json` | dataset facts, sentiment and rating, headline metrics, method | none |
| `themes.json` | 5 themes: definition, count, sentiment, subthemes, source split, quotes, interpretation, overlap matrix | T1 to T5 |
| `findings.json` | the top 3 findings with volume, impact and evidence | F1 to F3 |
| `questions.json` | answers to the nine discovery questions with evidence strength and gaps | Q1 to Q9 |
| `behaviour.json` | settling-speed classes, bases and confidence, patterns, comparison of quick versus open | class names |
| `alternatives.json` | what people use instead (other apps, payment apps, spreadsheets, chat groups) | A1 to A4 |
| `segments.json` | patterns by group type, how people pay, expense type, group size and source, plus hand-picked examples of roles, talk outside the app and why people add expenses | `CAT_*`, `SRC_*` and others |
| `unmet_needs.json` | 14 unmet needs with frequency, evidence and the opportunity each links to | N01 to N14 |
| `opportunities.json` | 9 prioritised opportunities with scoring, hypotheses and success metrics | O1 to O9 |
| `evidence.json` | 340 verified quotes: review id, source, URL, date, what each supports | EV001 and up |
| `limitations.json` | dataset biases and method limits | none |
| `reviews.json` | all 2,837 items with their theme, issue, need, alternative and settling-speed labels | `record_id` such as `GP-0245`, `RD-0030`, `YT-0156`, `AR-0036` |
| `trust.json` | workflow stages, collection funnel, source coverage, bias handling, validation numbers, golden-set status | S1 to S8 |
| `ask_ready.json` | prepared answers for the nine questions and the suggested questions | Q1 to Q9 |
| `manifest.json` | generation time, master-file SHA-256, file sizes | none |

Every file carries `schema_version`, `generated_at` and `dataset_reviews`. Evidence fields come from the data; fields ending in `_hypothesis`, the impact judgement and the success metrics in `opportunities.json` are recommendations, not findings.

## 3. Running the API

```
python -m pip install -r requirements.txt
python -m uvicorn backend.api.main:app --port 8000        # docs at http://localhost:8000/docs
python -m pytest tests -q
```

Environment variables (all optional, see `backend/api/settings.py` and `.env.example`): `PRECOMPUTED_ANALYSIS_DIR`, `UPLOAD_DIR`, `MASTER_CSV`, `GOLDEN_DIR`, `CORS_ORIGINS`, `LOG_LEVEL`,
`MAX_UPLOAD_MB` (10), `MAX_UPLOAD_ROWS` (20000), `PUBLIC_MODE` (on by default). No API key is needed for the precomputed analysis. The precomputed files are loaded into memory at start-up and the API never writes to `analysis/` or `output/`.

Architecture: `main.py` (app, CORS, request log with `X-Request-ID`, error handlers) routes to `routers/analysis.py`, `reviews.py`, `insights.py`, `llm.py`, `golden.py`, `temp.py` and `uploads.py`.
`store.py` gives read-only cached access to the JSON files; `uploads/` holds the file checks and the processor plug-in point.

### Response format

* Success: `{"data": ..., "meta": {...}}`. `meta.source` is `"precomputed"` for the analysis.
* Lists: `meta.page`, `page_size` (1 to 200, default 25), `total`, `total_pages`. An out-of-range page returns 404 `page_out_of_range`.
* Errors: `{"error": {"code", "message", "details"}}`, with codes such as `invalid_filter` (422, details list the allowed values), `invalid_request` (422), `<kind>_not_found` (404),
  `upload_rejected` (422, 413 or 415), `duplicate_upload` (409), `analysis_unavailable` (503) and `internal_error` (500).
* Detail endpoints expand referenced quotes into `data.evidence_quotes` (turn off with `?expand_evidence=false`).

### Endpoints (prefix `/api/v1`, plus `GET /health`)

| Endpoint | Purpose and filters |
|---|---|
| `GET /overview` | dashboard metrics |
| `GET /meta`, `GET /limitations` | dataset metadata, method, biases |
| `GET /themes`, `/themes/{T1..T5}` | theme summaries and detail with review ids and quotes |
| `GET /findings`, `/findings/{F1..F3}` | top findings |
| `GET /questions`, `/questions/{Q1..Q9}`, `/questions/{id}/brief` | the nine discovery questions, and a short AI-written brief of one answer |
| `GET /behaviour`, `/behaviour/classes/{slug}` | settling-speed analysis and comparison |
| `GET /settling?by=category\|settle_method\|source&min_n=` | settling-speed split per group type |
| `GET /alternatives`, `/alternatives/{A1..A4}` | what people use instead |
| `GET /segments`, `/segments/{dimension}?min_n=`, `/segments/{dimension}/{segment_id}` | dimensions: `group_type, settle_method, expense_type, group_size, source, roles, outside_talk, why_add` |
| `GET /unmet-needs?min_reviews=&linked_opportunity=`, `/unmet-needs/{N01..N14}` | unmet needs |
| `GET /opportunities?priority=High,Medium&theme=T3`, `/opportunities/{O1..O9}` | prioritised opportunities |
| `GET /mood?by=source\|theme\|issue\|category\|settle_method\|return_class\|year&min_n=&sort=` | sentiment mix per group, for the charts |
| `GET /trust` | workflow stages, funnel, validation, bias handling, golden-set status |
| `GET /evidence?theme=&supports=opportunity:O1&source=&sentiment=&review_id=&q=`, `/evidence/{EVnnn}` | verified quotes; `supports` is a prefix such as `finding:F1`, `theme:T3`, `question:Q4` |
| `GET /reviews?source=&sentiment=&theme=&return_class=&return_basis=&category=&issue=&unmet_need=&alternative=&opportunity=&rating_min=&rating_max=&date_from=&date_to=&q=&sort=&order=&include_text=`, `/reviews/{record_id}` | the items with source, URL and date |
| `GET /ask?q=` | the closest analysed question plus real reviews containing the words (keyword search, not an LLM) |
| `GET /ask/answer?q=` | a short answer written by Cloudflare Workers AI from retrieved reviews, with verified citations |
| `GET /llm/status`, `GET /llm/usage` | provider configuration (no secrets) and tracked usage |
| `POST /llm/analyse-review` | analyse one review (sentiment, themes, problem, verbatim quote) |
| `POST /temp/uploads/validate`, `/extract`, `/summarise` | temporary analysis of a visitor's CSV (section 4) |
| `POST /temp/golden/validate`, `/evaluate` | temporary evaluation of a visitor's golden set |
| `GET, POST /golden` and `/golden/{id}/...` | the official golden set: upload, evaluate, rows, set as primary (section 9) |
| `/uploads...` | stored-upload endpoints, available only when `PUBLIC_MODE=0` |

## 4. Upload CSV (temporary analysis)

The public site never stores a visitor's file. The browser sends it in short steps and keeps every result in the tab:

1. `POST /temp/uploads/validate`: checks the file and returns the accepted rows and any issues.
2. `POST /temp/uploads/extract`: the LLM reads a few reviews at a time (sentiment, one or two theme labels, the problem, one verbatim quote).
3. `POST /temp/uploads/summarise`: counts and percentages are computed in code; the LLM groups the labels into at most five themes and writes insights and opportunities labelled as hypotheses.

* Accepts `.csv` only (UTF-8; comma, semicolon, tab or pipe; 10 MB or less; 20,000 rows or fewer). Required: a review-text column (aliases such as `review_text, text, review, content, body, comment, feedback`).
  Optional and auto-mapped: `review_id, review_title, platform, source_url, review_date, rating`.
* File-level rejection uses clear codes: `unsupported_file_type, empty_file, not_text_csv, invalid_encoding, duplicate_columns, missing_required_column, too_many_rows, no_valid_rows, malformed_csv, file_too_large`.
  Row-level: rejected rows (`missing_review_text, review_text_too_short, review_text_too_long, column_count_mismatch, duplicate_in_file, duplicate_review_id`) and warnings that keep the row (`invalid_rating, invalid_date, invalid_url`).
* A quote that is not verbatim in its review is replaced by the start of the review itself; unverifiable citations are dropped; generated text containing digits is dropped.
  Files above `MAX_ANALYSIS_REVIEWS` rows are truncated and the result says how many rows were not analysed.
* Uploaded data can never change the precomputed Splitwise analysis (tests assert that the analysis files stay byte-identical).

## 5. Tests (`tests/`: about 70 automated tests; the live tests are opt-in and skipped by default)

* `test_analysis_data.py`: the master is 2,837 rows by 11 columns; the manifest hash matches; `reviews.json` equals the master; every one of the 340 quotes is verbatim in its source and matches its source, URL and date;
  every reference resolves; at most five themes; counts are consistent; settling-speed classes partition the dataset.
* `test_api.py`: envelope, pagination, filters, sorting, detail expansion, error codes, traceability from evidence to review to URL.
* `test_uploads.py`, `test_upload_analysis.py`: valid and invalid uploads, row-level issues, duplicates, size limits, storage separation, job status, plug-in processor and failure containment.
* `test_golden.py`: golden-set validation and agreement metrics. `test_public_site.py`: public mode, temporary analysis, nothing stored.
* `test_cloudflare_llm.py`: the LLM client with a fake provider. `test_live_cloudflare.py`: opt-in live check (`set RUN_LIVE_LLM_TESTS=1`).

## 6. Known limitations

See `analysis/limitations.json` (served at `/api/v1/limitations`): public posts lean toward problems; Google Play supplies 85% of the items; the group type is named in about half the items and the way of paying in about one in five;
only 139 items say outright how fast a balance settled and the rest are predictions; the 13 Reddit threads were chosen by searching for unpaid money, so they lean toward problems; quiet settlers leave no trace.

## 7. Website (`frontend/`)

React, TypeScript and Vite. All numbers, charts and quotes come from the API; nothing is hard-coded.

| Screen | Route | Content |
|---|---|---|
| Home | `/` | three entry cards |
| Feedback | `/overview/feedback` | Fetch data run, dataset file, KPIs, generated brief, mood charts |
| Analysis | `/overview/analysis` | ranked opportunities, recurring themes, settling speed, alternatives, who differs, unmet needs |
| AI Evidence Log | `/overview/evidence` | funnel, sources, biases, validation, limits |
| Golden data set | `/overview/golden` | the golden set against the engine, and a test with your own labels |
| Workflow | `/workflow` | the pipeline steps and method |
| Ask questions | `/ask` | the nine discovery questions or free text, each with real quotes |

When `frontend/dist` exists the API serves it (override with `FRONTEND_DIST`); `/api/*`, `/docs` and `/health` keep their JSON behaviour.

## 8. Cloudflare Workers AI (the only LLM provider)

* **Config** (backend only; `.env` is git-ignored, see `.env.example`): `CLOUDFLARE_ACCOUNT_ID`, `CLOUDFLARE_API_TOKEN`, optional `CLOUDFLARE_MODEL` (default `@cf/google/gemma-4-26b-a4b-it`),
  `CLOUDFLARE_DAILY_NEURON_BUDGET` (default 9000 of the free 10,000 a day), `MAX_ANALYSIS_REVIEWS` (default 300 per upload), `CLOUDFLARE_CONCURRENCY` (default 3).
  The token is never sent to the browser, logged or included in error messages.
* **Client** (`backend/llm.py`): REST call, JSON helper with schema validation, retries for 429, 5xx and timeouts, a disk cache so identical requests are never paid twice, and a daily neuron budget guard.
  Hidden "thinking" is switched off, which cuts the cost of a call sharply.
* **Usage ledger** (`llm_data/usage.jsonl`, summarised by `GET /llm/usage`): per request purpose, tokens, neurons, seconds and status.
* **Cost guide:** about 4.6 neurons per review plus a fixed 78 for grouping and insights.
* **Ask** (`GET /ask/answer`): retrieval is a keyword search; the model answers only from the retrieved reviews and must cite them; each citation is verified verbatim; answers are cached.
  Off-topic questions get a clear "outside what this engine knows" reply with no invented answer. The nine discovery questions are answered ahead of time (`analysis/ask_ready.json`).

## 9. Settling-speed classification and the golden set

**Classification.** Every item is placed as *Settles quickly*, *Stays open* or *Insufficient Evidence*, with a *basis* and a *confidence*. `Stated` and `Signalled` readings come from what the writer says and are the stronger evidence;
`Inferred` readings are predictions from stars, tone and issues and are never rated High. They show how a text reads, not how fast anyone paid, so comparisons that use them partly restate sentiment.
Rules: `scripts/sw_codes.py` and hand curation in `scripts/sw_curated.py`. Filters: `/reviews?return_class=&return_basis=&return_confidence=` (the parameter names are inherited from the earlier engine; the values are the settling-speed classes).

**Golden set** (`/api/v1/golden`): `POST /golden` validates a hand-labelled CSV (text, your sentiment and/or settling-speed label); `POST /golden/{id}/evaluate` runs the engine in the background;
`GET /golden/{id}/evaluation|rows|job` return agreement, Cohen's kappa, confusion matrices and a Full, Partial or Non-match for each row; `POST /golden/{id}/primary` chooses the set shown on the AI Evidence Log.
Sets are stored in `golden/`. Until one is uploaded the site claims no accuracy figure: agreement with labels is an accuracy estimate only if the set is representative and labelled independently of the engine.
