# 45 — Zoning-code reader: a hosted model compared with the label parser (Tier 2)

**Decision: committed on `claude/festive-archimedes-eyjbo6`; not merged, no
pull request. No live call has been made.** The tool is not a scoring
input: no new run or baseline follows from this change.

Asked by the operator on 2026-12-02: whether a cheaper hosted model could
do the reader's extraction step, and "Yes go ahead" to wiring one in for a
comparison on cost and reading per completed task.

## Tier and roles

Tier 2 (`STANDING_RISKS.md` § "Change tiers": credentials, external-service
integration). Three contexts that did not write the code: the risk register
before any code (`01_risk_register.md`), the adversarial review after it
and the re-check of its fixes (`02_review.md`). The strongest available
model ran every role; model names are omitted in this folder, as in
`reviews/23_rules_scraper/` (`test_no_model_names_anywhere_near` now covers
this folder, `env.template` and the new code).

Between runs: no `experiment_log.tsv`, no loop lock. One stale remote
branch `origin/autoresearch/atl-2026-05-05` exists (an ancestor of `main`,
noted in `reviews/17_tsv_mirror`); no run is open.

## What was built, and what was not

Built: `python rules_scrape.py --llm-check`. For each section the
`label_value` parser reads, one HTTPS POST to the provider's runtime host
with the `--llm` system prompt, the section between its markers, the field
names and the schema; no tools. The reply goes through the unchanged
`parse_llm_reply` and `verify()`. Output:
`rules_out/llm_check.<provider>.<fingerprint>.json` and `.md`, per section,
district and field: parser value, model value, value on file, one of seven
results, the tokens of each reply. No candidate, no diff, no watch state.
Two models are compared by running it once per model id: both go through
one request shape.

Narrower than first offered, on the register's advice:

- **A hosted model's records cannot enter a candidate.** The check is the
  only use of the hosted path. Every prose section in the registry is on
  the terms-blocked mirror, so `--llm` reaches nothing today anyway.
- **No token capture on the model-CLI path**, which is byte-identical
  (goldens: argv hash, cache key, cache entry keys).
- **`label_value` sections only.** Today that is four sections of two
  official PDFs, about twenty values.

**What this can and cannot decide.** It shows that the wiring works, what a
section costs in tokens, and whether a model reads plain label lines as the
parser does. It cannot decide which model reads prose better: label lines
are the easy case, one reply per section is one sample, and agreement with
the parser is not a check of the value. The comparison worth its cost needs
official prose text the operator placed in `rules_inbox/` and hand-checked
`--assisted` records as the reference; that is a later change with its own
review.

## The register, item by item

Status per item is in `02_review.md` (the reviewer's table and the fixes).
Deviations and open items:

| Item | State |
|---|---|
| LP-08 | Done after the review. The two key prefixes in the guard are from the author's and the reviewer's knowledge of the formats, not from a documentation page. |
| LP-11 | **Open, operator decision.** `AI_AGENT_TOKENS` lists one vendor's crawler names; robots.txt was never read for another vendor's. Either record that the pages may be read by the second vendor's model, or grow the list (it changes fetching for three other tools: its own review). The README says so. |
| LP-28 | The prompt says "do not convert units" and the verifier wants the field's unit: counted apart in the files, not changed (it would change the CLI cache key). |
| LP-30 | No count before the first call (the check cannot count ahead); a line at the first call and the budget instead. |
| LP-35 | Deferred with hosted records in a candidate. |
| LP-40 | **No live run.** No host has its terms reviewed in the registry, so a first run needs the registry filled in by the operator or `--allow-unreviewed-terms` for that one run, by the operator's written go-ahead. When it is run, this note gets who ran it, where the key was, the calls and the tokens. |

## Existing assertions changed (LP-39)

| Test | Change | Why |
|---|---|---|
| `PdfTests.test_requirements_unchanged` | third-party imports `{requests}` to `{requests, dotenv}` | `hosted_config` reads `.env` with `dotenv_values` (already in `requirements.txt`, unchanged) without touching `os.environ`. |
| `OutputGuardTests.test_static_writes_go_through_safe_write` | stronger | Every function definition, keyed by class and name; a same-named method can no longer hide another or inherit the temp-file exemption (LP-18). |
| `TermsBlockTests.test_no_switch_lifts_the_block` (`test_rules_local_files`) | functions reading the environment: `hosted_config` added | Not on the register's expected list. It reads three named variables; none reaches the terms block. |
| `test_env_template_guard` | one test added | LP-08. |

Nothing else in the existing tests was edited.

## What was read about the provider's API, and what is not confirmed

Read on 2026-12-02 from the provider's documentation pages: the runtime
host and the chat endpoint path, bearer API keys and their variable name,
the constrained-output field of that endpoint and its schema subset (which
refuses `maxLength`; `maxItems` is not listed either way, so both are
dropped from the request and enforced in code), the stop reasons, the usage
fields, and that the model first asked about is served only through an
inference profile id and always reasons.

Not confirmed anywhere but by a live call: that the constrained-output
field is accepted for each model compared (each model's page lists
"structured outputs", without naming the endpoint); that a `:` in a model
id is accepted percent-encoded; the key prefixes. A model whose output cap
is under 16,384 tokens answers 400 and the run stops after one call.

## Verified

| Check | Result |
|---|---|
| Model-CLI path, `verify()`, candidate and diff writers | AST-identical to the commit before (author's comparison of 21 definitions; the reviewer's of the whole module). |
| Scraper tests | 240 (`test_rules_*.py`), 46 of them new in `test_rules_llm_check.py`. |
| Guard tests | 62 in `test_env_template_guard.py`; the real `env.template` passes the checker. |
| Full root suite | In the last line of this note. |
| Key, error bodies, model id | In no file outside the gitignored cache and never on the console (tests with a marker key; the reviewers' probes). |

## For the operator

To run a first comparison, in this order:

1. A provider account with access to the models to compare, in one region.
2. An expiring API key whose policy allows only invoking those models, in
   `.env` as `AWS_BEARER_TOKEN_BEDROCK`; `RULES_LLM_BEDROCK_REGION` and
   `RULES_LLM_BEDROCK_MODEL` beside it. Take the key out before a run.
3. The terms of the two official hosts read, and `terms_reviewed_by` /
   `terms_reviewed_on` filled in `rules_sources.json` (a human edit,
   between runs), or a written go-ahead to pass `--allow-unreviewed-terms`
   once. Sending a page's text to a model provider is a use of that text.
4. The LP-11 decision above.
5. `python rules_scrape.py --llm-check --jurisdiction union_city
   --jurisdiction fid`, once per model id. Worst case per run: 8 calls,
   each the section's text in and up to 16,384 tokens out.

Full root suite at the commit of this note: 1,889 tests OK.
