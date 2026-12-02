# 02 — Reviews after the change, and what was done

> Tier 2. Two independent reviewers in fresh contexts, neither of which
> wrote the code: an adversarial review of the first commit (`51aa7de`),
> then a re-check of the fix commit (`c25808d`). Both were given the code
> and the requirements (`CLAUDE.md`, `STANDING_RISKS.md`,
> `01_risk_register.md`, `reviews/23_rules_scraper/02_risk_review.md`), not
> the author's conclusions. Neither edited the repository; no network, no
> database. Model names are omitted, as in `reviews/23_rules_scraper/`.

## Review of `51aa7de`

14 scripts, about 330 direct cases, 78 mutants (55 killed, 22 survived, one
invalid). Verified by it: no key leak (also through real `requests`
exception classes with the key and URL in their text: the class name only),
no guard bypass, no path of a model record to the candidate; 92 hostile
region, model and key values refused; a 403 body never read on the real
transport; a 302 never followed and a netrc entry not used; `os.environ`
unchanged; live run, replay and live re-run byte-identical; `--offline`
makes no call; the three importers of the module load with hostile values
in the three variables; the model-CLI path, `verify()` and the candidate
and diff writers AST-identical to the commit before (only `build_parser`,
`run` and `scrape` changed; 61 definitions added, none removed); every item
of the register's "Do not build" list respected.

**Blocking findings: three, one cause.**

| # | Finding | Severity | Done |
|---|---|---|---|
| F1 | A reply whose `district` or `field` is a list or an object was cached first and then crashed `parse_llm_reply` (`TypeError`): every later run, `--offline` included, crashed on the cache entry until it was deleted by hand | blocking | `reply_shape_problem`: the model's JSON must be exactly `{"records": [...]}` with at most 60 records, each a flat object of at most 12 scalar values, strings of at most 4,000 characters that encode as UTF-8. Checked before anything is cached and again when a cache entry is read. Anything else is "reply rejected (...)", not cached. `parse_llm_reply` is unchanged. |
| F2 | A lone surrogate in a quote raised `UnicodeEncodeError` at the cache write: nothing cached, so each re-run paid for the call and crashed again | blocking | Same check. |
| F3 | Nesting of about 1,000 to 10,000 levels passed `strict_json` and raised `RecursionError` in the JSON writer on one interpreter version (not the suite's) | blocking | Same check (flat records only); depths 1,000 and 5,000 are in the hostile table. |
| F4 | A model id with a `:` version suffix was refused | should fix | `:` allowed; it is percent-encoded into the one path segment. ARNs are still refused (`/`, and the `arn:` prefix). **Not checked against the provider:** its reference shows the colon raw; the encoded form is what its SDK sends, to the author's knowledge. |
| F5 | LP-08 not done: a key of this type under the region or model variable, or in a comment, passed the hook and CI | should fix | Two prefixes added to `_TOKEN` in `.githooks/check_env_template.py`, with a test (`test_hosted_model_key_shapes_fail_anywhere`). **The prefixes are from the author's and the reviewer's knowledge of the key formats; the provider's documentation shows no literal key.** |
| F6 | Tokens of billed but failed replies (a reply cut at the limit bills up to 16,384 output tokens) appeared nowhere | should fix | The console prints what the run was billed, from every 200 reply, failed and cut ones included. The files stay cache-only (LP-23). |
| F7 | LP-30's "to ask / cached" line before the first call did not exist | should fix | **Deviation, kept:** the check is offered sections as `scrape` cuts them and cannot count ahead. A line is printed at the first model call with the budget and the replies read from the cache so far; `--llm-max-calls` (default 8) bounds the spend. |
| F8 | Two guards were tested against the module's own constants: widening the body keys or dropping 401/403 from the stopping statuses passed the suite | should fix | Literals in the tests: the four body keys, `(400, 401, 403, 404)`, `(429, 503)`, the output limit, the three timeouts, the reply cap, the default budget. |
| F9 | A reply of the wrong top-level shape was cached and read "compared" (every row "model missing"); more than 60 records were cut silently | should fix | Same check as F1: "reply rejected". |
| F10 | A throttle with no call left read "not asked (budget)" for a section that had been called, and slept first | nit | "call failed (throttled)", no wait. |
| F11 | The `.md` kept Markdown links, images and raw HTML from model quotes | nit | `_md_untrusted` (and see N1 below). |
| F12 | An unwritable report folder, or a `Refused` from `scrape`, gave a traceback after paid calls | nit | REFUSED, exit 1; cached replies kept. |
| F13 | `--llm-max-calls` without `--llm-check` was ignored; `--no-open-run-check` and `--local-db-only` were accepted with it | nit | Refused. |
| F14 | README listed six row results (there are seven), no section statuses, no word on the retry | nit | README and docstring. |
| F15 | A hand-edited, re-hashed cache entry with `NaN` crashed the final write; `called_on` accepted `2026-99-99` | nit | Read back with `strict_json`; a real ASCII date; the reply's shape re-checked. |
| note 10 | Comparison files could be written into the tracked `reviews/23_rules_scraper/` | operator note | Inside the repository they go only under `rules_out/` or `rules_cache/` (refused before any network). |

Surviving mutants that mattered, and the test added for each: an extra
body key (literal pin), 401/403 not stopping (literal pin), retries not
counted (`chk.calls`), the terms gate skipped on a cached reply (gate before
cache, tested), the registry-unchanged check dropped (edit during the run:
exit 1, nothing written), model records emitted into the scrape result
(`IsolationTests`), a region with dots or two digits (table), a 3xx or 500
retried on Retry-After (table).

## Re-check of `c25808d`

206 hostile replies, each run live, live again and offline (618 runs): no
uncaught exception, no cache file for a rejected reply, both files always
strict JSON; boundaries exact (60/61 records, 12/13 keys, 4,000/4,001
characters). 32 tampered cache entries, 19 hostile API envelopes, 31 model
ids, 15 regions, 20 flag and path combinations, 50 mutants.
**Blocking: none.**

| # | Finding | Severity | Done |
|---|---|---|---|
| N1 | `_md_untrusted` did not escape the backslash: a quote `\[x\](u)` rendered as a link, bare URLs autolinked, `a\|b` broke the cell | medium | One pass: the backslash first, then every character that starts a link, an autolink, an image, a tag, emphasis, a code span or a cell break. Tested on the rejected table and on the rows table (an accepted quote carrying a link). |
| N2 | A cache write failure after a billed reply was a traceback and the reply was lost | low | "call failed (the reply cache is not writable)" and no further call; an unusable cache folder is found before any call. |
| N3 | A `.md` write failure left a new `.json` beside a stale `.md` | low | Both are rendered first; the `.md` is written first. |
| N4 | Live files differ from the replay when a section failed (live "call failed", replay "not asked (offline, no cached reply)") | low | Documented: byte-identity holds when every asked section was answered and cached. |
| N5 | The tracked-folder test wrote into the repository when the guard regressed (the reviewer's mutant left two files in `reviews/23_rules_scraper/`, which it deleted) | low | The test sweeps any stray file in a cleanup. |
| N6 | `arnold...` refused as an ARN; README said `rules_out/` only; the read timeout pinned only as >= 120 | trivial | `arn:`; README names both folders; literals. |

Survivors of the re-check with a test added: the `Refused` catch after
`scrape`, key strings of a record unchecked, an accepted quote through the
plain escaper, the "without usage figures" tally, the first-call line
printed once.

## After the fixes

- `python -m unittest discover tests`: the result is in `03_decision_note.md`.
- The fixes of the re-check (N1 to N6) were not sent to a third review:
  they narrow what is accepted or written, each has a test, and N1's
  escaping was checked against the re-check's own cases.
