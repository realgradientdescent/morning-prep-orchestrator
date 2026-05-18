# Morning Prep Orchestrator

A practical chief-of-staff style automation that turns your messy morning inputs into one tight daily brief.

This MVP reads:
- **Gmail** for urgent messages and follow-ups
- **Google Calendar** for today's meetings
- **Obsidian / Markdown notes** for continuity from prior briefs and project context
- **Slack** *(optional connector)*
- **Linear** *(optional connector)*

Then it writes a Markdown brief with:
- top priorities
- meetings that need prep
- must-reply items
- unresolved carryover
- source coverage / gaps

## Why this exists

Most people start the day by context-switching across five tools and ten open loops.
This project compresses that chaos into one reviewable artifact you can schedule every morning.

## Honest MVP scope

**Working now**
- Gmail connector
- Google Calendar connector
- Vault / Markdown notes connector
- Markdown brief output
- Fixture-driven demo mode
- Optional Slack / Linear connectors if tokens are provided

**Not pretending yet**
- no background web app
- no vector DB
- no magic ranking model
- no fake "agent OS" theater

## Repo structure

- `src/morning_prep_orchestrator/` — core package
- `tests/` — unit tests and fixtures
- `docs/mvp-spec.md` — product spec
- `examples/config.example.toml` — starter config

## Quickstart

### 1) Demo mode with fixtures

```bash
PYTHONPATH=src python3 -m morning_prep_orchestrator.cli \
  --config examples/config.example.toml \
  --fixtures tests/fixtures \
  --output output/demo-brief.md
```

### 2) Install editable package

```bash
python -m pip install -e .
```

Optional extras:

```bash
python -m pip install -e .[dev]
python -m pip install -e .[google]
```

### 3) Run tests

```bash
PYTHONPATH=src python3 -m pytest -q
```

## Live Google usage

For Gmail + Calendar, point config to an existing Google OAuth **authorized user token JSON**.
This repo does **not** run the OAuth login flow itself yet; it expects a token you already created elsewhere.
The Google libraries are imported lazily so the core package remains lightweight.

If the token is revoked or expired, the run should still complete and mark Gmail / Calendar as skipped in the coverage section instead of crashing.

## Current live/runtime status

- Gmail live connector: implemented
- Google Calendar live connector: implemented
- Notes connector: implemented
- Slack live connector: optional, token-based, graceful failure handling
- Linear live connector: optional, API-key-based, graceful failure handling

This means the repo is useful today even if only notes are available; missing or broken connectors are surfaced as explicit gaps.

## Example output sections

- Today's Priority
- Meetings Requiring Prep
- Must Reply
- Carryover From Prior Notes
- Slack Mentions *(optional)*
- Linear Issues *(optional)*
- Coverage / Gaps

## Shipping notes

This repo is intentionally CLI-first. That keeps it easy to schedule via cron, Hermes, GitHub Actions, or any basic automation runner.
