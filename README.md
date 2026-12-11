# AI Early Cancer Digest

Lightweight local pipeline for a human-reviewed digest covering:

- papers
- funding calls
- job opportunities

The intended workflow is:

1. A scheduled Codex automation, or a manual action in the local setup page, runs the digest workflow.
2. Codex reads the review queue and drafts a weekly HTML newsletter.
3. A human reviewer checks the draft and tells Codex whether to revise or approve it.
4. Sending is handled later, after approval.

## Why this shape

This repo deliberately avoids direct API calls to OpenAI. The automation uses Codex itself for selection and drafting, while the local Python code handles deterministic tasks:

- fetching feeds
- storing items in SQLite
- deduplicating by URL
- assigning a heuristic relevance score
- exporting a review queue
- generating a fallback draft template

## Project layout

- [digest/cli.py](/Users/gao05/Documents/Playground/ai-early-cancer-digest/digest/cli.py)
- [digest/fetch.py](/Users/gao05/Documents/Playground/ai-early-cancer-digest/digest/fetch.py)
- [digest/drafts.py](/Users/gao05/Documents/Playground/ai-early-cancer-digest/digest/drafts.py)
- [digest/site.py](/Users/gao05/Documents/Playground/ai-early-cancer-digest/digest/site.py)
- [data/sources.json](/Users/gao05/Documents/Playground/ai-early-cancer-digest/data/sources.json)
- [drafts](/Users/gao05/Documents/Playground/ai-early-cancer-digest/drafts)
- [docs/index.html](/Users/gao05/Documents/Playground/ai-early-cancer-digest/docs/index.html)

## Local commands

Initialize the database:

```bash
python3 -m digest.cli init-db
```

Fetch new items from configured feeds:

```bash
python3 -m digest.cli ingest
```

Export the reviewer queue for Codex and the human reviewer:

```bash
python3 -m digest.cli export-review
```

Generate the current HTML email draft:

```bash
python3 -m digest.cli generate-draft
```

Build the static history page:

```bash
python3 -m digest.cli build-site
```

Update an item's workflow status:

```bash
python3 -m digest.cli set-status 12 approved
```

## Review states

- `new`: newly fetched and not yet reviewed
- `reviewed`: accepted into the review pool
- `drafted`: already used in a draft
- `approved`: approved by the human reviewer
- `sent`: already distributed
- `rejected`: not relevant

## How the automation should behave

The digest automation should:

1. Run `python3 -m digest.cli run-digest` to collect keyword-filtered candidates and write [review_queue.md](/Users/gao05/Documents/Playground/ai-early-cancer-digest/review_queue.md).
2. Codex reads each candidate's title, abstract, or job description, then marks it `reviewed` or `rejected`.
3. Generate `drafts/YYYY-MM-DD.html` and `drafts/YYYY-MM-DD.txt`: reviewed papers appear once, while reviewed or previously drafted Funding and Jobs remain eligible during their configured windows.
4. Refresh the public archive in [docs/index.html](/Users/gao05/Documents/Playground/ai-early-cancer-digest/docs/index.html). The historical database is available only through local Setup.
5. Keep factual statements tied to the linked sources, and do not send anything automatically.

### Weekly catch-up automation

The active Codex automation checks hourly after the Friday 09:00 Europe/London
issue becomes due. If the issue is not yet published, it retries when this
computer and the network are available. It generates the HTML and text drafts,
updates the web archive, and notifies the organizer. It does not open a mail
client or send email; review the page and prepare the email manually.

The older macOS LaunchAgent is disabled because its Terminal handoff timed out.
`python3 -m digest.friday run` remains a manual fallback for a due Friday issue.
Its logs and successful-run marker are in
`~/Library/Application Support/AI Early Cancer Digest/`.

Paper selection uses the preceding seven days and does not repeat an already drafted paper. Funding and Jobs use the preceding 30 days and repeat in each digest while their source still lists them and they remain inside that window. The item cap for each category comes from the editable configuration; it is not silently changed by the command line.

## Notes on source quality

- The default `paper` sources combine a targeted arXiv feed across `cs.AI`, `cs.LG`, `cs.CV`, and `stat.ML`; medRxiv oncology preprints; broad PubMed-indexed published papers; a curated PubMed query targeting high-impact and AACR journals; and venue-validated Crossref proceedings for CVPR, MICCAI, MIDL, ML4H, NeurIPS, ICLR, and ISBI. The high-impact query searches the preceding 45 issue-publication days, so online-first articles enter when their issue is released even if PubMed ranks them far behind newly indexed records. The digest still applies its configured weekly window before publication. Published sources rank ahead of the combined preprint pool, which is then ordered by relevance and recency within the overall paper limit.
- The broad PubMed query is date-scoped to the past seven publication days before its 100-result limit is applied. PubMed DOIs are retained and shown in the email when available; PMID is the fallback.
- `funding` includes Cancer Research UK news, UKRI opportunities, NIH/NCI cancer opportunities through the public Grants.gov API, and the ACED Manchester and Cambridge funding pages.
- `job` now includes a Cambridge research-vacancies page scrape, a jobs.ac.uk cancer-and-AI search scrape, and the manual watchlist.
- Heuristic relevance is intentionally strict for `paper` items to avoid false positives like generic AI screening papers that are unrelated to cancer.

## If you move the folder

If you relocate the project directory later, the code will still work as long as you run commands from the new repo root, because paths are resolved relative to the package root.

The one thing that must be updated after a move is the Codex automation `cwd`. Once you tell me the new path, I can update that scheduled job in one step.

## Publishing on GitHub Pages

The public digest archive lives at [docs/index.html](/Users/gao05/Documents/Playground/ai-early-cancer-digest/docs/index.html). Use the `main` branch and `/docs` folder for GitHub Pages. Share the [archive](https://zeyugaoai.github.io/EDAIDigest/) for reading or the `drafts` folder for plain-text copies.

To edit settings or prepare email, run `python3 -m digest.cli serve-setup` and open [local Setup](http://127.0.0.1:8765/setup.html). The editable settings are stored in the ignored `data/settings.json`; newly installed copies have no addresses preconfigured. Setup serves generated files from `.local-site/` and does not rebuild the public archive.

Typical flow:

```bash
python3 -m digest.cli run-digest
git add -- docs/index.html drafts/
git commit -m "Update digest and site"
git push origin main
```

Then enable GitHub Pages in the repository settings with:

- Source: `Deploy from a branch`
- Branch: `main`
- Folder: `/docs`

## Next practical steps

- Replace or expand the default feed list with your real target sources.
- Tighten the keyword-based relevance rules in [digest/relevance.py](/Users/gao05/Documents/Playground/ai-early-cancer-digest/digest/relevance.py).
- Add source-specific scrapers for important funding and jobs pages that do not expose RSS.
- Add a separate approve-and-send step only after the draft review process is stable.
