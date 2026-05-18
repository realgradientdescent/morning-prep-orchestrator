from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass
class MessageItem:
    id: str
    sender: str
    subject: str
    snippet: str
    unread: bool = False
    hours_ago: float = 0.0
    source_url: str | None = None


@dataclass
class CalendarEvent:
    id: str
    title: str
    start_at: datetime | None = None
    start_in_hours: float | None = None
    attendees: list[str] = field(default_factory=list)
    location: str | None = None


@dataclass
class NoteItem:
    path: str
    title: str
    content: str


@dataclass
class SlackItem:
    id: str
    channel: str
    user: str
    text: str
    hours_ago: float = 0.0


@dataclass
class LinearItem:
    id: str
    title: str
    priority: int | None = None
    state: str | None = None
    due_in_days: int | None = None


@dataclass
class CoverageEntry:
    source: str
    included: bool
    reason: str


@dataclass
class BriefContext:
    owner_name: str
    generated_at: datetime
    timezone: str
    gmail: list[MessageItem]
    calendar: list[CalendarEvent]
    notes: list[NoteItem]
    slack: list[SlackItem]
    linear: list[LinearItem]
    coverage: list[CoverageEntry]
    metadata: dict[str, Any] = field(default_factory=dict)
