from __future__ import annotations

import re
from typing import Iterable

from .models import CalendarEvent, LinearItem, MessageItem, NoteItem, SlackItem

URGENT_WORDS = {'urgent', 'asap', 'blocker', 'blocked', 'today', 'need', 'before', 'invoice'}
TODO_PATTERN = re.compile(r'(?im)^[-*]\s*(todo|follow up|waiting|blocked)[:\- ]?(.+)?$')


def score_message(item: MessageItem) -> float:
    text = f'{item.subject} {item.snippet}'.lower()
    score = 0.0
    score += 4.0 if item.unread else 0.0
    score += 5.0 if any(word in text for word in URGENT_WORDS) else 0.0
    score += max(0.0, 4.0 - min(item.hours_ago, 4.0))
    if 'newsletter' in item.sender.lower():
        score -= 5.0
    return score


def score_event(item: CalendarEvent) -> float:
    score = 2.0
    if item.start_in_hours is not None:
        score += max(0.0, 8.0 - min(item.start_in_hours, 8.0))
    if len(item.attendees) >= 2:
        score += 1.0
    if item.location and 'zoom' in item.location.lower():
        score += 0.5
    return score


def score_linear(item: LinearItem) -> float:
    score = 0.0
    if item.priority is not None:
        score += max(0.0, 5.0 - float(item.priority))
    if item.due_in_days is not None and item.due_in_days <= 1:
        score += 3.0
    if (item.state or '').lower() == 'in progress':
        score += 1.0
    return score


def extract_carryover(notes: Iterable[NoteItem]) -> list[str]:
    carryover: list[str] = []
    for note in notes:
        for match in TODO_PATTERN.finditer(note.content):
            text = (match.group(2) or '').strip() or match.group(0).strip('-* ')
            carryover.append(text)
    return carryover


def top_messages(items: list[MessageItem], limit: int = 3) -> list[MessageItem]:
    return sorted(items, key=score_message, reverse=True)[:limit]


def top_events(items: list[CalendarEvent], limit: int = 3) -> list[CalendarEvent]:
    return sorted(items, key=score_event, reverse=True)[:limit]


def top_linear(items: list[LinearItem], limit: int = 3) -> list[LinearItem]:
    return sorted(items, key=score_linear, reverse=True)[:limit]


def summarize_priority(messages: list[MessageItem], events: list[CalendarEvent], linear_items: list[LinearItem], carryover: list[str]) -> str:
    if messages:
        top = top_messages(messages, 1)[0]
        return f'Respond to {top.sender} about "{top.subject}" and align the day around the most time-sensitive open loop.'
    if events:
        top = top_events(events, 1)[0]
        return f'Prepare for {top.title} first; it is the nearest meeting with meaningful context switching cost.'
    if linear_items:
        top = top_linear(linear_items, 1)[0]
        return f'Push {top.id}: {top.title} forward before starting new work.'
    if carryover:
        return f"Close yesterday's main carryover: {carryover[0]}"
    return 'No urgent signals detected; use the first focused block for your highest-leverage build task.'
