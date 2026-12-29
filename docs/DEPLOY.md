# Deploying the Splitwise Discovery Engine

The whole product is one Vercel project: the built website (static files) and the Python API (one serverless function, `api/index.py`).

## How the public site behaves
- The Splitwise analysis, the dataset and the golden set are files in the project. They are permanent and read-only.
- Anything a visitor uploads (a review CSV or a hand-labelled golden set) is analysed in a **temporary session**: the file is checked, read by the LLM a few reviews at a time, and the result is kept only in that visitor's browser tab. Nothing is written to the server, nobody else can see it, and it is gone when the tab closes.
- `PUBLIC_MODE` is on by default. It switches off every endpoint that could store, replace or delete a file. Set `PUBLIC_MODE=0` only on your own computer if you want the stored-upload endpoints.
- There is no per-visitor limit. The only guard is Cloudflare's own free daily allowance (10,000 neurons, reset at 00:00 UTC). The app's daily budget counter lives in the function's temporary folder, so it is not shared between function instances. When the allowance runs out, the AI features show a clear message until the next day. The prepared answers to the nine discovery questions keep working because they are stored files.

## Before you push to GitHub
1. Confirm `.env` is git-ignored (it is) and that no key appears in any committed file. Never upload `.env`.
2. Run the tests: `python -m pytest tests -q` (all pass; the live AI tests are skipped unless you opt in).
3. Build the website once: `cd frontend && npm ci && npm run build`.
4. `.gitignore` already leaves out `raw/`, `uploads/`, `llm_data/`, `frontend/node_modules/`, `frontend/dist/` and the portable `.python/` and `.node/` folders.

## Steps
1. Create a **public** GitHub repository and push the project folder.
2. In Vercel: **Add New, then Project, then import the repository**. Leave the framework as "Other". `vercel.json` already sets the build command, the output folder and the function.
3. In **Settings, then Environment Variables**, add `CLOUDFLARE_ACCOUNT_ID` and `CLOUDFLARE_API_TOKEN` (and optionally `CLOUDFLARE_MODEL`). These stay on the server; the website never sees them.
4. Deploy. Pushing to the main branch redeploys automatically.
5. Open the live address and check: the home page, Fetch data on the Feedback page, Ask (one of the nine questions and one free-text question), and Upload CSV with a small file.
6. Put the live address in `README.md` (the "Live app" row) and in the deck and the AI Evidence Log.

## Limits to know
- A function may run for at most 300 seconds (the Hobby plan maximum). Each AI request the site makes takes well under a minute, so a 300-review file is analysed as about 25 short requests.
- The function's disk is read-only except `/tmp`, which is cleared when the function restarts. That is why nothing is stored.
- Python functions are limited to 500 MB unzipped. The project is far below that.
- This engine has not been deployed yet. The first deployment is the real test; the temporary-analysis flow has been tested locally with the live AI provider.
