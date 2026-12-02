# AI strategy analyst

General-purpose strategy analysis for any company, market and geography. The model extracts cited evidence. Deterministic code scores it. A reasoning layer turns the scores into a decision, and a verification gate blocks the report when a citation does not survive a second look.

This repository used to be `ai-market-research-agent`. The Python package is still importable under `research_agent` for one release. New commands use `ai-strategy-analyst`.

## What it does

1. **Frame** the work as one decision question, a thesis that could be wrong, three sub-claims with thresholds, kill criteria, and an issue tree.
2. **Gather** web results and, if you pass `--docs`, local files. Every fact becomes an `Evidence` record: value, unit, year, verbatim quote, scope, level, source.
3. **Run the course modules** from purpose through practice. The model only extracts. Code scores with fixed rules.
4. **Reason:** pivotal drivers and a causal chain, ratios against named rivals, tensions between modules, insights (so what / why now / what would change my mind), and a red-team of the recommendation.
5. **Report** in Markdown or a plain-text PDF. Each section ends with a conclusion. Lint checks P1–P23 are printed. A failed citation stops the file from being written.

Nothing in the code is specific to one company or industry. The command at the bottom of this file is only an example.

## Install

```bash
pip install -r requirements.txt
pip install -e .
```

`pypdf` is only needed to read PDF files in `--docs`. The report PDF writer does not need it.

Offline, with no API key:

```bash
ai-strategy-analyst run \
  --company "Helios Instruments" \
  --market "industrial sensor software" \
  --geo "Germany" \
  --demo \
  --out report.md
```

`--demo` fills every stage from a synthetic fixture. The company, market and geography you pass are written into that fixture so the same path runs for any subject. The numbers are not facts about that subject. The verification gate still refetches the fixture pages and matches every quote.

A live run uses the same scoring code:

```bash
export STRATEGY_LLM_API_KEY=...          # or the original RESEARCH_LLM_API_KEY
export STRATEGY_LLM_BASE_URL=https://api.openai.com/v1   # optional
export STRATEGY_LLM_MODEL=gpt-4o-mini                     # optional
ai-strategy-analyst run --company "..." --market "..." --geo "..." --out report.md
```

If no key is set, the command exits and tells you to pass `--demo`. It does not silently switch.

## Usage

```text
ai-strategy-analyst run \
  --company "<name>" \
  --market "<market>" \
  --geo "<region>" \
  [--sbu "<a>" --sbu "<b>"] \
  [--competitor "<c>" ...] \
  [--question "<decision question>"] \
  [--docs ./folder] \
  [--profile strategy-report|capstone] \
  [--glossary-fr] \
  [--out report.md|report.pdf]
```

`--profile strategy-report` (the default) is question-led. `--profile capstone` groups the same modules into the three capstone blocks (corporate, business, CSR) and prints **20 minutes** of presentation and **10 minutes** of questions, which is the official capstone timing. Some session slides say 30 + 15. Those figures are not used.

`--glossary-fr` prints the French headword after the first use of each framework term. The report stays in English.

Developer flags, same pipeline: `--demo`, `--resume`, `--only <module>`. `--only industry` (or `M4`) stops after that stage. `--resume` reloads the last cached run for the same company, market, geography and profile (`STRATEGY_CACHE_DIR`, default `.cache/ai-strategy-analyst`).

`python -m ai_strategy_analyst run ...` is the same entry point. `python -m research_agent "subject" --demo` still runs, and prints that the command has moved.

## Module chain

```text
company, market, geography, SBUs, competitors, question, docs
  → gather (search + documents) → Evidence
  → R1 frame (question, thesis, kill criteria, issue tree)
  → M1 purpose → M2 PESTEL → M3 scenarios → M4 industry
  → M5 stakeholders → M6 capabilities → M7 positioning
  → re-frame once, only if the evidence contradicts the question
  → M8 corporate → M9 process → M11 gap → M13 CSR
  → R2 drivers → R3 benchmark
  → M10 options → M12 suitability / acceptability / feasibility
  → M14 change → M15 practice
  → R4 tensions (refreshed here so rules that read M12, M13 and M14 can fire)
  → R5 insights → R6 red-team → R7 conclusions
  → R8 verification gate → M16 report
```

M13 is scored before the tensions because the stated-versus-actual rule reads it. The report still prints modules in course order. Sessions 9 and 10 add nothing beyond the evaluation grid.

Each module is `extract → score → so what → check → render`.

## How scoring works

The model is not allowed to invent a force score, a VRIO label, a ratio, or a rank. Those come from code. Conventions are printed in every report and are not course doctrine. Where a slide and the glossary disagree, the slide governs the score and the glossary governs the wording.

| Piece | Rule |
|---|---|
| Six forces | The original 1–5 indicator rules, plus **public authorities**. Labels: ≤2.5 weak, <3.5 average, ≥3.5 strong, ≥4.5 very strong. No indicators means "insufficient evidence". |
| Attractiveness | 6 − mean force score, over forces that have evidence. Called attractive only at ≥3.5. |
| HHI | Supplementary lower bound. DOJ/FTC bands are printed as supplementary context, not as a course rule. A market definition and a missing-player check are required. |
| Life cycle | Growth and net entry/exit pick development, growth, shake-out, maturity or decline. The rivalry label is checked against that stage. |
| KSF | Each strong or very strong force maps to the slide's response (procurement, brand, loyalty, innovation, lobbying, and so on). |
| Strategic groups | Two axes that have to be specific to the sector. Groups are companies. Segments are customers. |
| VRIO | Valuable → rare → inimitable → organised, on a **capability**, with an as-of date and named rivals. The fifth outcome, unexploited advantage, is kept and labelled "(Barney; not on the slide)". |
| Value split | Willingness to pay − cost, split between the firm (price − cost) and the buyer. |
| PESTEL | At most six pivotal variables, ranked by impact × uncertainty. Each needs a direction. |
| Scenarios | High uncertainty produces two or three named scenarios and early-warning indicators. An option is robust only if it survives all of them. |
| Stakeholders | Power × attention: key players, sleeping giants, gadflies, irrelevants. Stance needs 3 of 5 rows. |
| BCG | Relative share ≥ 1 and growth ≥ market growth. The four slide limits are printed next to the chart. |
| Buy, ally, or do it yourself | Lookup on urgency, uncertainty, and soft versus hard resources. |
| S/A/F | Pass / Partial / Fail. Ranked by fails, then partials. Not averaged. ROCE and payback are computed only when the inputs are sourced. |
| Gaps | Actual versus objective, versus the company's own past, and versus a comparable. |
| Benchmark | Growth rates and gaps at two dates, against the best rival and the rival median. A different currency or metric definition is excluded. User-supplied rivals are never dropped. |
| Drivers | Top two or three by impact × uncertainty. The chain ends in an economic quantity. An assumed link on the critical path requires a sensitivity. |
| Tensions | Code compares module results: strength versus structure, KSF versus threshold capability, stated versus actual, option versus feasibility, exploit versus explore, and the other rules in the spec. |
| Insights | Must contain a number and a named comparator, a mechanism, a decision, a "why now", and a "what would change my mind", and must differ from a baseline summary. |
| Confidence | High only when every critical-path link has two independent sources, every ±20% and ±1-step sensitivity survives, and the disconfirming search found nothing material. One failure is Medium. Two or more is Low. |
| Recommendations | At most four. Each has an owner, a KPI with a target and a date, an impact, a prerequisite, a risk, and a trigger. |

## Search and models

Search is pluggable.

- **Default:** DuckDuckGo HTML, with retries, then Wikipedia OpenSearch if DuckDuckGo returns nothing. Results are cached.
- **Paid, only when the key is set:** `TAVILY_API_KEY`, `SERPER_API_KEY`, `BRAVE_API_KEY`. They are tried after the free providers. `STRATEGY_SEARCH_PROVIDER` forces one of them and still falls back.
- **Optional data API:** `STRATEGY_DATA_API_KEY` and `STRATEGY_DATA_BASE_URL`. If either is missing, no data call is made.

The model client is the existing OpenAI-compatible HTTP client, behind `STRATEGY_LLM_PROVIDER` (default `openai_compatible`). Register another class with `register_provider` if you need a different protocol. Keys stay in the environment. Do not commit them.

## Verification and lint

Before the file is written, the gate:

1. Refetches every cited URL and records the status. A dead page, or a redirect to another site, fails.
2. Checks that the stored quote appears in the fetched text, with whitespace collapsed.
3. Recomputes every number in the ledger from the evidence (ratios, growth, force scores, HHI, value split).
4. Sends the load-bearing claims (the ones on the causal chain and the shortlist) to a second pass. With an API key that pass is a separate prompt that sees only the claim and its sources. In `--demo` it is a deterministic check, so the pipeline runs with no key. Disagreements are printed. They do not by themselves block the file.
5. Skips claims marked as background.
6. Prints a ledger of every check.

A failure of (1) or (2) raises P15 and **no report file is written**. A number that does not recompute blocks as well.

Lint P1–P23 (company-level VRIO, missing so-what, relative words without a ratio, an unfalsifiable question, a generic insight, an unsourced M&A failure rate, and the rest) is a table at the end of the report. Errors block. Warnings are printed and the report still ships. The tool records a CSR gap and does **not** decide whether it is ambition ahead of delivery or greenwashing.

## Tests

```bash
pytest -q
```

The suite covers the scoring rules, the lint checks, the verification gate (including a quote that is not on the page and a number that does not recompute), and a full `--demo` report.

## Example

BytePlus in Hong Kong is one way to call the tool. It is not a special case in the code. Facts for a live run come from the sources gathered at run time.

```bash
ai-strategy-analyst run \
  --company "BytePlus" \
  --market "enterprise AI cloud and generative-AI platform market" \
  --geo "Hong Kong" \
  --competitor "AWS" --competitor "Microsoft Azure" --competitor "Google Cloud" \
  --competitor "Alibaba Cloud" --competitor "Huawei Cloud" --competitor "Tencent Cloud" \
  --profile strategy-report \
  --out byteplus.md
```

Add `--demo` only if you want the synthetic fixture under those names. Add `--profile capstone` for the three-block layout.

## Live runs and the fixture

`--demo` is the only path that loads the offline fixture. A live run writes every thesis, so-what, and suitability line from the options and evidence of that run. Where a figure is missing, the section says **insufficient evidence** and the confidence level drops. It does not reuse another company's numbers or options.

Lint **P24** blocks the file if a live report contains a known fixture phrase (for example the demo company, its peer names, or its option names) or an empty citation `[]`.

`STRATEGY_LLM_TEMPERATURE` sets the sampling temperature. Use `omit` for models that reject the field. If a model such as `gpt-6.1-terra` returns an error about `temperature`, the client retries the same call without it.

Search for a live run uses several queries per module, plus one set per named competitor and geography. The free providers still run. A paid adapter is queried as well when its API key is set. `STRATEGY_MIN_SOURCES` (default 12) is the target number of readable pages. Missing it is a warning in the sources section, not a fabricated fact.

## Limitations

- Demo figures are synthetic. They exercise the pipeline. They are not research.
- A live run is only as good as the pages the search layer can read. Quotes that are not verbatim in those pages are dropped. If a kept citation fails the refetch, you get an error instead of a report.
- The second pass in `--demo` is deterministic. It does not call a second model.
- French glossary entries store the French headword and an English paraphrase. The design spec did not include the textbook's verbatim French sentences, so those sentences are not invented here.
- The plain PDF is wrapped text, not a designed slide deck. The capstone profile does not delete modules to hit 10–12 pages.
- Willingness to pay, culture, and whether an advantage will last are listed under "Needs human judgement". The tool does not decide them.
- HHI bands, the very-strong force cut, BCG thresholds, and the Pass/Partial/Fail scale are conventions. They are labelled as such in the report.
