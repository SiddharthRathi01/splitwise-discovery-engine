# Splitwise Discovery Engine

An AI-powered discovery engine that reads public feedback about Splitwise and shared expenses and turns it into evidence a product team can act on: how people feel, what goes wrong when they add, split and settle expenses, and which product opportunities could raise the share of shared expenses that are **fully settled within 7 days of being added**. Every finding links back to the real review, comment or article behind it.

[![Live app](https://img.shields.io/badge/Live%20app-splitwise--discovery.vercel.app-0e7c7b?style=for-the-badge)](https://splitwise-discovery.vercel.app)
[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/SiddharthRathi01/splitwise-discovery-engine/blob/main/notebook/Splitwise_Discovery_Engine.ipynb)

## Explore the project
| | |
|---|---|
| **Live app** | [splitwise-discovery.vercel.app](https://splitwise-discovery.vercel.app): overview, analysis, AI Evidence Log, golden data set, workflow and Ask Questions |
| **AI Evidence Log** | [Splitwise_AI_Evidence_Log.pdf](docs/Splitwise_AI_Evidence_Log.pdf): sources, how the engine works, validation, safeguards and limitations |
| **Dataset** | [splitwise_discovery_master.csv](output/splitwise_discovery_master.csv): 2,837 public reviews, comments and articles, each with its source link |
| **Golden data set** | [golden_data_set.csv](golden/golden_data_set.csv): 20 comments labelled by hand to test the engine |
| **Runnable workflow** | [Colab notebook](notebook/Splitwise_Discovery_Engine.ipynb): the six steps written out; press *Run all* |

## What the engine does
| Step | What happens | Result |
|---|---|---|
| **1 · Collect** | Public Google Play reviews, YouTube comments, Reddit threads and articles | 17,205 pieces collected |
| **2 · Clean** | Duplicates, spam and off-topic items removed; every item must have its own source page | 2,837 items kept |
| **3 · Read** | Each item is read for sentiment, the problem raised and what it says about how fast a balance settles | 92.5% given a settling-speed reading |
| **4 · Group** | Problems and unmet needs are grouped into recurring themes | 5 themes, 14 unmet needs |
| **5 · Prioritise** | Opportunities are scored on reach, how unhappy people are, evidence strength, closeness to settling and impact | 9 ranked opportunities, each with a product brief |
| **6 · Prove** | Every finding links to verbatim quotes and their source | 341 quotes, each checked word for word |

The live app also runs the engine on a CSV a visitor uploads (with an LLM on Cloudflare Workers AI) and answers free-text questions about the feedback, each answer backed by quotes that are checked word for word. A visitor's file is analysed for that visit only and is never stored.

## Key findings
- **Where it hurts:** frustration gathers at two moments. Paying back (808 reviews, 43% unhappy) centres on the settle-up flow and paying through UPI, PayPal or bank transfer. Adding expenses (575 reviews, 56% unhappy) centres on the free plan's daily limit, trips in several currencies and unequal splits.
- **What works:** being easy and simple to use is praised in 797 reviews, 71% of them positive.
- **Most requested change:** free use for regular groups with no daily cap, raised in 247 reviews (8.7%).
- **Top opportunities:**
  1. Make "who pays whom, how much, and how" unmistakable at the end (score 88)
  2. Help the person who is owed to ask, without it feeling like asking (79)
  3. A group view of what is still open, and a clear way to close it (73)
- **Settling speed:** 99 items describe balances staying open and 40 describe settling quickly. These are what people wrote, not settling rates.

## How the results were checked
- **Golden set:** 20 comments labelled by hand, then analysed by the engine: 15 full matches, 2 partial, 3 non-matches (sentiment 80% agreement, settling speed 80%).
- **Quotes:** all 341 quotes shown in the analysis appear word for word in the original text.
- **Sentiment:** a random re-read of 60 labels agreed on 47 (78%).
- **Bias:** Google Play is 85% of the data, so every mood chart is shown per source; the AI Evidence Log explains this and the quiet settlers who leave no post.

## Built with
React and TypeScript (website), FastAPI (API), Cloudflare Workers AI (LLM for live analysis and answers), Vercel (hosting). Only public pages were used: no logged-in pages or app data, and no names, usernames, phone numbers or payment details are stored.

## What is inside
| Folder | What it holds |
|---|---|
| `frontend/` | The website (React + TypeScript): overview, analysis, AI Evidence Log, golden data set, workflow, Ask Questions |
| `backend/`, `api/` | The API (FastAPI): the analysis, the live LLM engine, temporary analysis of visitors' files |
| `analysis/` | The analysis results the website reads (read-only) |
| `output/` | The dataset: 2,837 public items, each with its source link |
| `golden/` | The hand-labelled golden set |
| `notebook/` | The runnable Colab notebook of the six-step workflow |
| `docs/` | The AI Evidence Log (PDF), backend notes and the deployment guide |
| `scripts/` | The collection, cleaning, analysis and report-building scripts |
| `tests/` | Automated tests |
