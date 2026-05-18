from __future__ import annotations

from datetime import datetime

from .models import BriefContext
from .ranking import extract_carryover, summarize_priority, top_events, top_linear, top_messages


def _fmt_hours(value: float | None) -> str:
    if value is None:
        return 'unknown time'
    return f'in {value:.1f}h'


def render_markdown(context: BriefContext) -> str:
    carryover = extract_carryover(context.notes)
    lead = summarize_priority(context.gmail, context.calendar, context.linear, carryover)
    top_mail = top_messages(context.gmail)
    top_cal = top_events(context.calendar)
    top_lin = top_linear(context.linear)

    lines: list[str] = []
    lines.append('# Morning Prep Brief')
    lines.append('')
    lines.append(f'**For:** {context.owner_name}  ')
    lines.append(f'**Generated:** {context.generated_at.strftime("%Y-%m-%d %H:%M:%S")}  ')
    lines.append(f'**Timezone:** {context.timezone}')
    lines.append('')
    lines.append("## Today's Priority")
    lines.append(lead)
    lines.append('')

    lines.append('## Meetings Requiring Prep')
    if top_cal:
        for event in top_cal:
            attendees = ', '.join(event.attendees) if event.attendees else 'no attendee list'
            lines.append(f'- **{event.title}** ({_fmt_hours(event.start_in_hours)}) — attendees: {attendees}')
    else:
        lines.append('- No meetings loaded.')
    lines.append('')

    lines.append('## Must Reply')
    if top_mail:
        for item in top_mail:
            unread = 'unread' if item.unread else 'read'
            lines.append(f'- **{item.subject}** from {item.sender} ({unread}, {item.hours_ago:.1f}h ago) — {item.snippet}')
    else:
        lines.append('- No urgent messages loaded.')
    lines.append('')

    lines.append('## Carryover From Prior Notes')
    if carryover:
        for item in carryover[:5]:
            lines.append(f'- {item}')
    else:
        lines.append('- No carryover extracted from notes.')
    lines.append('')

    lines.append('## Slack Mentions')
    if context.slack:
        for item in context.slack[:5]:
            lines.append(f'- {item.channel} — {item.user}: {item.text}')
    else:
        lines.append('- No Slack items loaded.')
    lines.append('')

    lines.append('## Linear Issues')
    if top_lin:
        for item in top_lin:
            lines.append(f'- **{item.id}** {item.title} — state: {item.state or "unknown"}, priority: {item.priority if item.priority is not None else "n/a"}')
    else:
        lines.append('- No Linear issues loaded.')
    lines.append('')

    lines.append('## Coverage / Gaps')
    for item in context.coverage:
        status = 'included' if item.included else 'skipped'
        lines.append(f'- **{item.source}**: {status} — {item.reason}')
    lines.append('')

    lines.append('## Bottom Line')
    lines.append('Start with the top reply or prep item, then use the brief as your anti-chaos checklist instead of reopening every tool.')
    return "\n".join(lines).strip() + "\n"
