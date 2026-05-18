# Morning Prep Orchestrator MVP Spec

## Goal
Build a CLI-first automation that compiles a useful morning brief from real work surfaces and writes a durable Markdown artifact.

## User
A founder / operator / PM / builder who wakes up to Gmail, Calendar, notes, and task systems and wants one "what matters today" answer.

## Inputs
- Gmail messages from a configurable lookback window
- Today's Google Calendar events
- Prior Markdown notes / prior brief files
- Optional Slack messages
- Optional Linear issues

## Outputs
A Markdown brief containing:
1. Recommended priority
2. Meetings requiring prep
3. Must-reply messages
4. Carryover / unresolved items
5. Optional Slack / Linear sections
6. Coverage report showing which sources were included or skipped

## Product constraints
- CLI-first, no UI required
- Repo must run in fixture mode without external APIs
- Live connectors must fail gracefully and report gaps instead of crashing
- No secrets in repo

## Scoring / prioritization heuristics
- urgent senders and unread messages rise
- meetings within next 8 hours rise
- notes containing TODO / follow-up / waiting / blocked are surfaced
- explicit due dates / high-priority Linear issues rise

## MVP acceptance criteria
- can generate a full brief from fixtures
- can write Markdown output to a target path
- can read Google Calendar and Gmail when a valid authorized-user token exists
- reports missing Slack / Linear credentials clearly
- reports revoked / expired Google auth clearly without crashing
- unit tests cover ranking and rendering behavior
