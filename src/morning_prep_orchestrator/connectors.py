from __future__ import annotations

import glob
import json
import math
import os
from datetime import datetime, timedelta, timezone
from email.utils import parseaddr
from pathlib import Path
from urllib import request
from urllib.error import HTTPError, URLError

from .models import CalendarEvent, CoverageEntry, LinearItem, MessageItem, NoteItem, SlackItem


def _json_fixture(path: Path):
    return json.loads(path.read_text())


def load_gmail(section: dict, fixtures_dir: str | None = None) -> tuple[list[MessageItem], CoverageEntry]:
    if not section.get('enabled', False):
        return [], CoverageEntry('gmail', False, 'disabled in config')
    mode = section.get('mode', 'fixtures')
    if mode == 'fixtures':
        fixture_path = Path(fixtures_dir or 'tests/fixtures') / 'gmail.json'
        if not fixture_path.exists():
            return [], CoverageEntry('gmail', False, f'fixture missing: {fixture_path}')
        items = [
            MessageItem(
                id=row['id'],
                sender=row['from'],
                subject=row['subject'],
                snippet=row.get('snippet', ''),
                unread=bool(row.get('unread', False)),
                hours_ago=float(row.get('hours_ago', 0.0)),
            )
            for row in _json_fixture(fixture_path)
        ]
        return items, CoverageEntry('gmail', True, f'loaded {len(items)} fixture messages')

    token_path = section.get('token_path')
    if not token_path or not Path(token_path).exists():
        return [], CoverageEntry('gmail', False, 'token file missing')

    try:
        from google.oauth2.credentials import Credentials
        from google.auth.transport.requests import Request
        from googleapiclient.discovery import build
    except Exception as exc:
        return [], CoverageEntry('gmail', False, f'google deps unavailable: {exc.__class__.__name__}')

    try:
        creds = Credentials.from_authorized_user_file(token_path, ['https://www.googleapis.com/auth/gmail.readonly'])
        if creds.expired and creds.refresh_token:
            creds.refresh(Request())
        service = build('gmail', 'v1', credentials=creds, cache_discovery=False)
    except Exception as exc:
        return [], CoverageEntry('gmail', False, f'google auth failed: {exc.__class__.__name__}')
    max_results = int(section.get('max_messages', 10))
    lookback_hours = float(section.get('lookback_hours', 48))
    query_days = max(1, math.ceil(lookback_hours / 24))
    try:
        resp = service.users().messages().list(userId='me', maxResults=max_results * 3, q=f'newer_than:{query_days}d').execute()
    except Exception as exc:
        return [], CoverageEntry('gmail', False, f'gmail query failed: {exc.__class__.__name__}')
    messages = []
    for row in resp.get('messages', []):
        try:
            full = service.users().messages().get(userId='me', id=row['id'], format='metadata', metadataHeaders=['Subject', 'From']).execute()
        except Exception:
            continue
        headers = {h['name']: h['value'] for h in full.get('payload', {}).get('headers', [])}
        labels = set(full.get('labelIds', []))
        internal_ms = int(full.get('internalDate', '0'))
        hours_ago = max(0.0, (datetime.now(timezone.utc) - datetime.fromtimestamp(internal_ms / 1000, tz=timezone.utc)).total_seconds() / 3600) if internal_ms else 0.0
        if hours_ago > lookback_hours:
            continue
        messages.append(MessageItem(
            id=full['id'],
            sender=parseaddr(headers.get('From', ''))[1] or headers.get('From', 'unknown'),
            subject=headers.get('Subject', '(no subject)'),
            snippet=full.get('snippet', ''),
            unread='UNREAD' in labels,
            hours_ago=hours_ago,
        ))
    messages = messages[:max_results]
    return messages, CoverageEntry('gmail', True, f'loaded {len(messages)} live Gmail messages')


def load_calendar(section: dict, fixtures_dir: str | None = None) -> tuple[list[CalendarEvent], CoverageEntry]:
    if not section.get('enabled', False):
        return [], CoverageEntry('calendar', False, 'disabled in config')
    mode = section.get('mode', 'fixtures')
    if mode == 'fixtures':
        fixture_path = Path(fixtures_dir or 'tests/fixtures') / 'calendar.json'
        if not fixture_path.exists():
            return [], CoverageEntry('calendar', False, f'fixture missing: {fixture_path}')
        items = [
            CalendarEvent(
                id=row['id'],
                title=row['title'],
                start_in_hours=float(row.get('start_in_hours', 0.0)),
                attendees=list(row.get('attendees', [])),
                location=row.get('location'),
            )
            for row in _json_fixture(fixture_path)
        ]
        return items, CoverageEntry('calendar', True, f'loaded {len(items)} fixture events')

    token_path = section.get('token_path')
    if not token_path or not Path(token_path).exists():
        return [], CoverageEntry('calendar', False, 'token file missing')

    try:
        from google.oauth2.credentials import Credentials
        from google.auth.transport.requests import Request
        from googleapiclient.discovery import build
    except Exception as exc:
        return [], CoverageEntry('calendar', False, f'google deps unavailable: {exc.__class__.__name__}')

    try:
        creds = Credentials.from_authorized_user_file(token_path, ['https://www.googleapis.com/auth/calendar.readonly'])
        if creds.expired and creds.refresh_token:
            creds.refresh(Request())
        service = build('calendar', 'v3', credentials=creds, cache_discovery=False)
    except Exception as exc:
        return [], CoverageEntry('calendar', False, f'google auth failed: {exc.__class__.__name__}')
    now = datetime.now(timezone.utc)
    until = now + timedelta(hours=int(section.get('window_hours', 14)))
    try:
        resp = service.events().list(
            calendarId='primary',
            timeMin=now.isoformat(),
            timeMax=until.isoformat(),
            singleEvents=True,
            orderBy='startTime',
        ).execute()
    except Exception as exc:
        return [], CoverageEntry('calendar', False, f'calendar query failed: {exc.__class__.__name__}')
    events = []
    for row in resp.get('items', []):
        start_raw = row.get('start', {}).get('dateTime')
        if not start_raw:
            continue
        start_at = datetime.fromisoformat(start_raw.replace('Z', '+00:00'))
        delta_hours = max(0.0, (start_at - now).total_seconds() / 3600)
        events.append(CalendarEvent(
            id=row['id'],
            title=row.get('summary', '(untitled event)'),
            start_at=start_at,
            start_in_hours=delta_hours,
            attendees=[a.get('email', 'unknown') for a in row.get('attendees', [])],
            location=row.get('location'),
        ))
    return events, CoverageEntry('calendar', True, f'loaded {len(events)} live Calendar events')


def load_notes(section: dict, fixtures_dir: str | None = None) -> tuple[list[NoteItem], CoverageEntry]:
    if not section.get('enabled', False):
        return [], CoverageEntry('notes', False, 'disabled in config')
    mode = section.get('mode', 'fixtures')
    if mode == 'fixtures':
        note_path = Path(fixtures_dir or 'tests/fixtures') / 'notes.md'
        if not note_path.exists():
            return [], CoverageEntry('notes', False, f'fixture missing: {note_path}')
        note = NoteItem(path=str(note_path), title='Yesterday', content=note_path.read_text())
        return [note], CoverageEntry('notes', True, 'loaded fixture note')

    matches = sorted(glob.glob(section.get('notes_glob', '*.md')), key=lambda p: Path(p).stat().st_mtime, reverse=True)
    max_notes = int(section.get('max_notes', 5))
    notes = []
    for path in matches[:max_notes]:
        p = Path(path)
        title = p.stem.replace('-', ' ').title()
        notes.append(NoteItem(path=str(p), title=title, content=p.read_text()))
    return notes, CoverageEntry('notes', True, f'loaded {len(notes)} markdown notes')


def load_slack(section: dict, fixtures_dir: str | None = None) -> tuple[list[SlackItem], CoverageEntry]:
    if not section.get('enabled', False):
        return [], CoverageEntry('slack', False, 'disabled in config')
    mode = section.get('mode', 'api')
    if mode == 'fixtures':
        fixture_path = Path(fixtures_dir or 'tests/fixtures') / 'slack.json'
        if not fixture_path.exists():
            return [], CoverageEntry('slack', False, f'fixture missing: {fixture_path}')
        items = [SlackItem(**row) for row in _json_fixture(fixture_path)]
        return items, CoverageEntry('slack', True, f'loaded {len(items)} fixture messages')

    token = os.getenv(section.get('bot_token_env', 'SLACK_BOT_TOKEN'), '')
    if not token:
        return [], CoverageEntry('slack', False, 'missing Slack bot token')
    channels = section.get('channels', [])
    if not channels:
        return [], CoverageEntry('slack', False, 'no Slack channels configured')

    items: list[SlackItem] = []
    for channel in channels:
        req = request.Request(
            f'https://slack.com/api/conversations.history?channel={channel}&limit=5',
            headers={'Authorization': f'Bearer {token}'},
        )
        try:
            with request.urlopen(req, timeout=20) as resp:
                payload = json.loads(resp.read().decode())
        except HTTPError as exc:
            return [], CoverageEntry('slack', False, f'Slack API error: {exc.code}')
        except (URLError, TimeoutError, json.JSONDecodeError) as exc:
            return [], CoverageEntry('slack', False, f'Slack transport failed: {exc.__class__.__name__}')
        except Exception as exc:
            return [], CoverageEntry('slack', False, f'Slack request failed: {exc.__class__.__name__}')
        if payload.get('ok') is False:
            return [], CoverageEntry('slack', False, f"Slack API rejected request: {payload.get('error', 'unknown_error')}")
        for row in payload.get('messages', []):
            items.append(SlackItem(
                id=row.get('ts', ''),
                channel=channel,
                user=row.get('user', 'unknown'),
                text=row.get('text', ''),
                hours_ago=0.0,
            ))
    return items, CoverageEntry('slack', True, f'loaded {len(items)} Slack messages')


def load_linear(section: dict, fixtures_dir: str | None = None) -> tuple[list[LinearItem], CoverageEntry]:
    if not section.get('enabled', False):
        return [], CoverageEntry('linear', False, 'disabled in config')
    mode = section.get('mode', 'api')
    if mode == 'fixtures':
        fixture_path = Path(fixtures_dir or 'tests/fixtures') / 'linear.json'
        if not fixture_path.exists():
            return [], CoverageEntry('linear', False, f'fixture missing: {fixture_path}')
        items = [LinearItem(**row) for row in _json_fixture(fixture_path)]
        return items, CoverageEntry('linear', True, f'loaded {len(items)} fixture issues')

    api_key = os.getenv(section.get('api_key_env', 'LINEAR_API_KEY'), '')
    if not api_key:
        return [], CoverageEntry('linear', False, 'missing Linear API key')

    query = {'query': '{ issues(first: 8) { nodes { identifier title priority state { name } dueDate } } }'}
    req = request.Request(
        'https://api.linear.app/graphql',
        data=json.dumps(query).encode(),
        headers={'Authorization': api_key, 'Content-Type': 'application/json'},
        method='POST',
    )
    try:
        with request.urlopen(req, timeout=20) as resp:
            payload = json.loads(resp.read().decode())
    except HTTPError as exc:
        return [], CoverageEntry('linear', False, f'Linear API error: {exc.code}')
    except (URLError, TimeoutError, json.JSONDecodeError) as exc:
        return [], CoverageEntry('linear', False, f'Linear transport failed: {exc.__class__.__name__}')
    except Exception as exc:
        return [], CoverageEntry('linear', False, f'Linear request failed: {exc.__class__.__name__}')
    if payload.get('errors'):
        first_error = payload['errors'][0]
        if isinstance(first_error, dict):
            message = first_error.get('message', 'unknown_error')
        else:
            message = str(first_error)
        return [], CoverageEntry('linear', False, f'Linear API rejected request: {message}')

    items = []
    for row in payload.get('data', {}).get('issues', {}).get('nodes', []):
        due_in_days = None
        due_raw = row.get('dueDate')
        if due_raw:
            try:
                due_date = datetime.fromisoformat(due_raw).date()
                due_in_days = (due_date - datetime.now(timezone.utc).date()).days
            except Exception:
                due_in_days = None
        items.append(LinearItem(
            id=row.get('identifier', ''),
            title=row.get('title', ''),
            priority=row.get('priority'),
            state=(row.get('state') or {}).get('name'),
            due_in_days=due_in_days,
        ))
    return items, CoverageEntry('linear', True, f'loaded {len(items)} Linear issues')
