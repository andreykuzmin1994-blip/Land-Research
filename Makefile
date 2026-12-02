# Makefile — operator targets for the Land Research autoresearch loop.
#
# Wraps the Python public API in runner.py (Phase 10 loop) and research.py so the human
# operator does not have to type `python -c "..."` ceremonies. Pure
# ergonomic sugar — does not modify the Five-File Contract layer
# (prepare.py, parameters.json, sources.json, program.md), does not
# replace the agent's role, does not change keep-or-revert semantics.
#
# Configuration-only file per appendix_a_county_connectors.md L72-73 —
# does not require the three-agent workflow.
#
# Conventions:
#   - `## description` after a target produces `make help` output.
#   - `.DEFAULT_GOAL := help` so bare `make` shows the menu.
#   - `==>` prefix on operator-visible messages.
#   - All targets are .PHONY (none produce artifacts at the target name).
#   - `set -euo pipefail` in any multi-command recipe.

SHELL          := /bin/bash
.DEFAULT_GOAL  := help

# ---------------------------------------------------------------------
# Variables (override via `make TARGET VAR=value`)
# ---------------------------------------------------------------------
# Today's UTC date, lowercase, matches runner._AUTORESEARCH_BRANCH_RE.
TAG     ?= atl-$(shell date -u +%Y-%m-%d)
MARKET  ?= atlanta
# Empty MAX means NEVER STOP. `make loop MAX=2` caps at 2 iterations.
MAX     ?=

# Setup Step 6 consent (AUTORESEARCH_MECHANICS.md): the human confirms the
# run's baseline before the loop iterates. Normal path: `make baseline`,
# review the row, then `make loop`/`loop-bg`/`daily`. `CONFIRM=1` lets the
# loop bootstrap a missing baseline and iterate without that review. It
# counts ONLY as the literal 1 typed on the make command line for that one
# invocation (an exported CONFIRM in the environment is ignored); it is the
# human's consent, and the agent never supplies it.
ifeq ($(origin CONFIRM)|$(strip $(CONFIRM)),command line|1)
CONFIRM_FLAG := --confirmed
CONFIRM_FWD  := CONFIRM=1
else
CONFIRM_FLAG :=
CONFIRM_FWD  :=
endif

# Aligned table of the TSV on stdin. `column` is not installed everywhere
# (util-linux / bsdmainutils), so fall back to awk (POSIX; `help` uses it
# too). Rendering must never fail a target: `make baseline` runs `make log`
# after recording the row, and `orient` is the no-DB light-tier snapshot
# (no Python, no runner import).
TSV_ALIGN = { if command -v column >/dev/null 2>&1; then \
	column -t -s "$$(printf '\t')"; \
	else \
	awk -F '\t' '{ n[NR] = NF; for (i = 1; i <= NF; i++) { c[NR, i] = $$i; if (length($$i) > w[i]) w[i] = length($$i) } } END { for (r = 1; r <= NR; r++) { s = ""; for (i = 1; i <= n[r]; i++) s = s (i > 1 ? "  " : "") sprintf("%-" w[i] "s", c[r, i]); sub(/ +$$/, "", s); print s } }'; \
	fi; }

# ---------------------------------------------------------------------
# Help (default target)
# ---------------------------------------------------------------------
.PHONY: help
help:  ## Show this help (default target).
	@echo "Land Research — autoresearch operator targets"
	@echo ""
	@echo "Usage: make <target> [VAR=value ...]"
	@echo ""
	@echo "Variables (override with VAR=value):"
	@printf "  %-12s %s\n" "TAG"     "autoresearch tag (current default: $(TAG))"
	@printf "  %-12s %s\n" "MARKET"  "target market (current default: $(MARKET))"
	@printf "  %-12s %s\n" "MAX"     "loop max_iterations (empty = NEVER STOP)"
	@printf "  %-12s %s\n" "CONFIRM" "1 = human consent to bootstrap a missing baseline unreviewed"
	@echo ""
	@echo "Targets:"
	@awk 'BEGIN {FS = ":.*##"} /^[a-zA-Z][a-zA-Z0-9_-]*:.*##/ \
	  { printf "  \033[36m%-14s\033[0m %s\n", $$1, $$2 }' $(MAKEFILE_LIST)
	@echo ""
	@echo "DAILY OPERATOR FLOW (use this):"
	@echo "  make daily          # one command: branch + verify + tmux loop"
	@echo "  make loop-attach    # see the running loop"
	@echo "  make tail           # live TSV stream from a 2nd terminal"
	@echo "  make status         # verify_setup + last 10 TSV rows"
	@echo "  make db-stats       # per-table row counts"
	@echo "  make halt           # exit the loop cleanly"
	@echo ""
	@echo "New run (new TAG -- make daily starts one each calendar day):"
	@echo "  make setup          # cut autoresearch/$(TAG) from main (make daily does this too)"
	@echo "  make baseline       # Setup Step 5: verify + lock, record the run's baseline"
	@echo "                      # Setup Step 6: review that row, then make daily / loop-bg"
	@echo "  (human only: append CONFIRM=1 to loop/loop-bg/daily to bootstrap unreviewed)"
	@echo ""
	@echo "First-run-only:"
	@echo "  make db-check       # sanity-check Supabase + PostGIS"

# ---------------------------------------------------------------------
# Setup phase (AUTORESEARCH_MECHANICS.md "Setup Sequence")
# ---------------------------------------------------------------------
.PHONY: setup
setup:  ## Cut autoresearch/<TAG> from clean main, push, run verify.
	@set -euo pipefail; \
	if [ -n "$$(git status --porcelain)" ]; then \
	  echo "==> ERROR: working tree is dirty. Commit or stash first."; \
	  git status --short; \
	  exit 1; \
	fi; \
	echo "==> syncing main from origin"; \
	git checkout main; \
	git pull --ff-only origin main; \
	echo "==> cutting autoresearch/$(TAG) from main"; \
	if git show-ref --verify --quiet refs/heads/autoresearch/$(TAG); then \
	  echo "==> ERROR: autoresearch/$(TAG) already exists locally."; \
	  echo "    Use a different TAG, e.g. make setup TAG=$(TAG)-2"; \
	  exit 1; \
	fi; \
	git checkout -b autoresearch/$(TAG); \
	echo "==> pushing autoresearch/$(TAG) to origin"; \
	git push -u origin autoresearch/$(TAG); \
	echo ""; \
	echo "==> branch ready. Running verify_setup..."
	@$(MAKE) --no-print-directory verify

.PHONY: verify
verify:  ## Run verify_setup(MARKET) and pretty-print the result.
	@python -c "import json, runner; \
	print(json.dumps(runner.verify_setup('$(MARKET)'), indent=2, default=str))"

.PHONY: db-check
db-check:  ## Run python prepare.py — Supabase + PostGIS sanity ping.
	@python prepare.py

# ---------------------------------------------------------------------
# Loop control
# ---------------------------------------------------------------------
.PHONY: _assert-autoresearch-branch
_assert-autoresearch-branch:
	@branch=$$(git rev-parse --abbrev-ref HEAD); \
	if ! echo "$$branch" | grep -qE '^autoresearch/[a-z0-9._-]+$$'; then \
	  echo "==> ERROR: current branch '$$branch' is not autoresearch/<tag>."; \
	  echo "    Run 'make setup' first, or 'git checkout autoresearch/<tag>'."; \
	  exit 1; \
	fi

.PHONY: baseline
baseline: _assert-autoresearch-branch  ## Setup Step 5: verify + loop lock, then record this run's baseline (once per run).
	@echo "==> running baseline experiment for market=$(MARKET) (verify_setup + loop lock first)"
	@python cli.py --json baseline --market '$(MARKET)' || { rc=$$?; \
	  echo "==> no baseline recorded for this run (exit $$rc; see above)."; \
	  echo "    2 = setup refused (verify_setup fail; wrong branch; this run already"; \
	  echo "        has a baseline -- start a new run with 'make setup TAG=...'; or an"; \
	  echo "        earlier attempt's rows could not be purged -- 'make db-check', retry);"; \
	  echo "    3 = a loop holds the lock ('make halt' first);"; \
	  echo "    1 = the attempt crashed/timed out (row logged; its rows are purged now,"; \
	  echo "        or before the next attempt evaluates) -- fix, then retry."; \
	  exit $$rc; }
	@echo ""
	@echo "==> baseline row appended to experiment_log.tsv:"
	@$(MAKE) --no-print-directory log || echo "==> (could not render the log; the row is recorded -- see 'python cli.py log')"
	@echo ""
	@echo "==> Setup Step 6: review the baseline above. Then start the loop: make loop-bg (or make daily / make loop)."

.PHONY: loop
loop: _assert-autoresearch-branch  ## Run experiment_loop (needs this run's baseline, or CONFIRM=1). NEVER STOP unless MAX is set.
	@if [ -f .halt ]; then \
	  echo "==> WARNING: .halt sentinel exists — the loop will exit immediately."; \
	  echo "    Run 'make unhalt' first to clear it."; \
	  exit 1; \
	fi
	@echo "==> starting experiment_loop(market=$(MARKET), max_iterations=$(if $(MAX),$(MAX),None))"
	@echo "==> halt with: 'make halt' from another shell, or set EXPERIMENT_LOOP_HALT=1"
	@python cli.py --no-color loop --market '$(MARKET)' $(if $(MAX),--max '$(MAX)',) $(CONFIRM_FLAG) || { rc=$$?; \
	  if [ $$rc -eq 2 ]; then \
	    echo "==> loop refused at setup (see the SetupError above). If this run has no baseline yet:"; \
	    echo "    make baseline    # record it (verify + lock), review the row, then re-run make loop"; \
	  elif [ $$rc -eq 3 ]; then \
	    echo "==> another loop holds the lock: 'make loop-attach' to see it, 'make halt' to stop it."; \
	  fi; \
	  exit $$rc; }

.PHONY: halt
halt:  ## Touch .halt — the running loop exits on next iteration boundary.
	@if [ -f .halt ]; then \
	  echo "==> .halt already exists ($(shell ls -l .halt 2>/dev/null | awk '{print $$6, $$7, $$8}'))"; \
	else \
	  touch .halt; \
	  echo "==> .halt sentinel created. The loop will exit on its next iteration boundary."; \
	fi

.PHONY: unhalt
unhalt:  ## Remove .halt — required before starting a new loop run.
	@rm -f .halt
	@echo "==> .halt sentinel removed."

# ---------------------------------------------------------------------
# Inspection (read-only)
# ---------------------------------------------------------------------
.PHONY: orient
orient:  ## Offline orientation snapshot: contract card + branch/run/TSV state (no DB).
	@echo "==> contract card: CLAUDE.md (invariants + how much orientation this session needs)"
	@echo ""
	@echo "==> current branch: $$(git rev-parse --abbrev-ref HEAD)"
	@echo ""
	@echo "==> autoresearch branches (most recent first):"
	@branches=$$(git branch --list 'autoresearch/*' --sort=-committerdate --format='  %(refname:short)  (%(committerdate:relative))'); \
	if [ -n "$$branches" ]; then echo "$$branches"; else echo "  (none — no runs started yet)"; fi
	@echo ""
	@if [ -f experiment_log.tsv ]; then \
	  echo "==> last 5 rows of experiment_log.tsv:"; \
	  (head -1 experiment_log.tsv; tail -5 experiment_log.tsv | grep -v '^commit\b' || true) \
	    | $(TSV_ALIGN); \
	else \
	  echo "==> no experiment_log.tsv yet (no baseline recorded — run 'make baseline', review it, then 'make loop')"; \
	fi
	@if [ -f .halt ]; then echo ""; echo "==> NOTE: .halt sentinel is set"; fi

.PHONY: status
status:  ## Print verify_setup + last 10 rows of experiment_log.tsv.
	@echo "==> verify_setup(market=$(MARKET))"
	@python -c "import json, runner; \
	print(json.dumps(runner.verify_setup('$(MARKET)'), indent=2, default=str))"
	@echo ""
	@if [ -f experiment_log.tsv ]; then \
	  echo "==> last 10 rows of experiment_log.tsv:"; \
	  (head -1 experiment_log.tsv; tail -10 experiment_log.tsv | grep -v '^commit\b' || true) \
	    | $(TSV_ALIGN); \
	else \
	  echo "==> experiment_log.tsv does not exist yet (run 'make baseline', review it, then 'make loop')"; \
	fi
	@if [ -f .halt ]; then echo ""; echo "==> NOTE: .halt sentinel is set"; fi

.PHONY: log
log:  ## Pretty-print full experiment_log.tsv as an aligned table.
	@if [ -f experiment_log.tsv ]; then \
	  $(TSV_ALIGN) < experiment_log.tsv; \
	else \
	  echo "==> no experiment_log.tsv yet"; \
	fi

.PHONY: tail
tail:  ## tail -f experiment_log.tsv for live monitoring (Ctrl-C to exit).
	@if [ ! -f experiment_log.tsv ]; then \
	  echo "==> waiting for experiment_log.tsv to be created..."; \
	  while [ ! -f experiment_log.tsv ]; do sleep 1; done; \
	fi
	@tail -f experiment_log.tsv

# Delegates to cli.py, which runs the same queries with proper cursor and
# connection handling (psycopg 3's execute() returns the cursor itself, so
# an inline python -c one-liner printed Cursor reprs instead of counts).
.PHONY: db-stats
db-stats:  ## Per-table row counts (parcels, parcel_scores, research_log, flagged_items).
	@python cli.py --no-color db-stats

# ---------------------------------------------------------------------
# Background / tmux loop control (R-733 ergonomic)
# ---------------------------------------------------------------------
# The Setup Step 6 pre-flight runs BEFORE tmux is spawned: a refusal inside
# the session would leave a dead 'loop' session blocking the next loop-bg.
# MAKEFLAGS is cleared in the session so a tmux server started earlier cannot
# leak a stale command-line variable; only the explicit literal is forwarded.
.PHONY: loop-bg
loop-bg: _assert-autoresearch-branch  ## Start the loop in a detached tmux session named 'loop' (needs this run's baseline, or CONFIRM=1).
	@if ! command -v tmux >/dev/null; then \
	  echo "==> tmux not installed. Run: sudo apt-get install -y tmux"; \
	  exit 1; \
	fi
	@if tmux has-session -t loop 2>/dev/null; then \
	  echo "==> tmux session 'loop' already exists. Attach with 'make loop-attach' or kill with 'tmux kill-session -t loop'."; \
	  exit 1; \
	fi
	@if [ -f .halt ]; then \
	  echo "==> WARNING: .halt sentinel exists. Run 'make unhalt' first."; \
	  exit 1; \
	fi
	@if [ -z "$(CONFIRM_FWD)" ] && ! python -c "import sys; import runner; sys.exit(0 if runner.current_run_has_baseline() else 1)"; then \
	  echo "==> this run has no baseline row in experiment_log.tsv yet (Setup Step 5/6)."; \
	  echo "    Run 'make baseline', review the row, then re-run this target."; \
	  echo "    (Bootstrapping without that review takes the human's explicit consent on the command line.)"; \
	  exit 1; \
	fi
	@tmux new-session -d -s loop \
	  "cd $(CURDIR) && MAKEFLAGS= make loop $(if $(MAX),MAX=$(MAX),) $(CONFIRM_FWD) 2>&1 | tee /tmp/loop-$$$$.log; echo; echo 'loop ended -- press any key'; read -n 1"
	@echo "==> loop started in detached tmux session 'loop'"
	@echo "==> attach:  make loop-attach"
	@echo "==> tail:    make tail"
	@echo "==> halt:    make halt"
	@if [ -n "$${CODESPACES:-}" ]; then \
	  echo ""; \
	  echo "==> WARNING: this is a GitHub Codespace. Codespaces STOP on idle"; \
	  echo "    (default 30 min after you disconnect; max 240 min). A detached"; \
	  echo "    tmux session does NOT keep the machine alive, so an overnight"; \
	  echo "    run will be cut short. Bump the timeout (Settings -> Codespaces"; \
	  echo "    or 'gh codespace edit --idle-timeout 240m') or use a durable"; \
	  echo "    host for multi-hour runs. See README 'Overnight runs'."; \
	fi

.PHONY: loop-attach
loop-attach:  ## Attach to the running 'loop' tmux session (Ctrl-B d to detach).
	@if ! tmux has-session -t loop 2>/dev/null; then \
	  echo "==> no tmux session named 'loop'. Start one with 'make loop-bg'."; \
	  exit 1; \
	fi
	@tmux attach -t loop

# ---------------------------------------------------------------------
# Durability mirror (reviews/17_tsv_mirror — the TSV remains canonical)
# ---------------------------------------------------------------------
.PHONY: mirror-backfill
mirror-backfill:  ## Reconcile experiment_log.tsv -> Postgres mirror (idempotent).
	@python -c "import json, runner; \
	print(json.dumps(runner.backfill_experiment_log_mirror(), indent=2))"

.PHONY: mirror-restore
mirror-restore:  ## Disaster recovery: rebuild a MISSING experiment_log.tsv from the mirror.
	@python cli.py --no-color mirror-restore

# ---------------------------------------------------------------------
# CoStar Excel import (reviews/19_costar_import) -- between runs only
# ---------------------------------------------------------------------
.PHONY: costar-import
costar-import:  ## Import a CoStar .xlsx: stats CSV + submarket areas + industrial land comps + building sale/lease comps (memo only). Between runs, before make baseline (refuses after it). FILE=path
	@if [ -z "$(FILE)" ]; then echo "==> usage: make costar-import FILE=path/to/export.xlsx"; exit 1; fi
	@python costar_import.py "$(FILE)"

# ---------------------------------------------------------------------
# Zoning import (reviews/21_zoning) -- between runs only
# ---------------------------------------------------------------------
.PHONY: site-fit
site-fit:  ## Building projections per parcel (read-only). ARGS='--parcel ID' or '--top 10'; add --export for SiteFit study files.
	@python cli.py --no-color site-fit $(ARGS)

.PHONY: zoning-import
zoning-import:  ## Write parcels.zoning from the city/county zoning layers in sources.json. Between runs, before make baseline (refuses after it).
	@python zoning_import.py $(ARGS)

# ---------------------------------------------------------------------
# Zoning-code scraper (reviews/23_rules_scraper) -- between runs only.
# Writes a CANDIDATE + diff under rules_out/; never zoning_rules.json.
# ---------------------------------------------------------------------
.PHONY: rules-scrape
rules-scrape:  ## Read the sources in rules_sources.json (URLs, and local official files in the gitignored rules_inbox/) and draft rules_out/zoning_rules.CANDIDATE.json + a diff against zoning_rules.json. Terms-blocked hosts are skipped. ARGS='--offline' / '--llm' / '--assisted FILE' / '--flags' / '--llm-check' (hosted-model comparison, no candidate).
	@python rules_scrape.py $(ARGS)

.PHONY: rules-watch
rules-watch:  ## Re-fetch the registered sources, report what changed (sections, Ord. No. dates, GIS edits). Never applies anything.
	@python rules_scrape.py --watch $(ARGS)

# ---------------------------------------------------------------------
# Flood / wetlands import (reviews/26_flood_wetlands) -- between runs only.
# Refuses until a human applies the parcel_hazards proposal to prepare.py.
# ---------------------------------------------------------------------
.PHONY: hazards-import
hazards-import:  ## Write parcel_hazards (FEMA NFHL flood zones, USFWS NWI wetlands) from the files in the gitignored hazards_inbox/ (ARGS='--mode rest' tries the public services, robots.txt permitting). Between runs, before make baseline (refuses after it).
	@python hazards_import.py $(ARGS)

# ---------------------------------------------------------------------
# Adjacency import (reviews/27_site_fit_buffers) -- between runs only.
# Refuses until a human applies the parcel_adjacency proposal to prepare.py.
# Exit codes: 0 imported, 1 refused, 2 database, 3 run has its baseline,
# 4 a zoning source failed (named; its territory reads as adjacency unknown).
# ---------------------------------------------------------------------
.PHONY: adjacency-import
adjacency-import:  ## Write parcel_adjacency (which boundary parts face which neighbour zoning) from the zoning layers in sources.json, robots.txt permitting. Between runs, before make baseline (refuses after it).
	@python adjacency_import.py $(ARGS)

# ---------------------------------------------------------------------
# Higher-level recipes
# ---------------------------------------------------------------------
.PHONY: resume
resume:  ## Switch to today's autoresearch branch (or the most recent) and pull.
	@set -euo pipefail; \
	target=$$(git branch --list 'autoresearch/*' --sort=-committerdate --format='%(refname:short)' | head -1); \
	if [ -z "$$target" ]; then \
	  echo "==> no autoresearch/* branches exist locally. Did you run 'make setup'?"; \
	  exit 1; \
	fi; \
	echo "==> resuming on $$target"; \
	git checkout "$$target"; \
	git pull origin "$$target"
	@$(MAKE) --no-print-directory db-stats

.PHONY: daily
daily:  ## ONE COMMAND: cut/resume autoresearch/<TAG>, verify infra, kick loop in tmux (refuses until the run has a baseline).
	@set -euo pipefail; \
	branch=$$(git rev-parse --abbrev-ref HEAD); \
	target="autoresearch/$(TAG)"; \
	if [ "$$branch" != "$$target" ]; then \
	  if git show-ref --verify --quiet "refs/heads/$$target"; then \
	    echo "==> autoresearch/$(TAG) already exists locally; switching"; \
	    git checkout "$$target"; \
	    git pull --ff-only origin "$$target" || true; \
	  else \
	    echo "==> cutting autoresearch/$(TAG) from main"; \
	    $(MAKE) --no-print-directory setup; \
	  fi; \
	else \
	  echo "==> already on $$target"; \
	  git pull --ff-only origin "$$target" || true; \
	fi
	@if [ -f .devcontainer/post-start.sh ] && [ -n "$${DATABASE_URL:-}" ] && [ ! -f .env ]; then \
	  bash .devcontainer/post-start.sh; \
	fi
	@$(MAKE) --no-print-directory db-check
	@$(MAKE) --no-print-directory loop-bg $(CONFIRM_FWD)

# ---------------------------------------------------------------------
# Tests + dev hygiene
# ---------------------------------------------------------------------
.PHONY: tests
tests:  ## Run the offline test suite (unittest, no network).
	@python -m unittest discover tests

.PHONY: clean-runtime
clean-runtime:  ## Remove runtime artifacts (snapshots, rankings, .halt). Preserves TSV.
	@rm -rf snapshots rankings harness_reports sources flagged
	@rm -f .halt
	@echo "==> cleared snapshots/ rankings/ harness_reports/ sources/ flagged/ and .halt"
	@echo "==> experiment_log.tsv preserved"
