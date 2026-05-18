from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from .config import get_section
from .connectors import load_calendar, load_gmail, load_linear, load_notes, load_slack
from .models import BriefContext
from .renderer import render_markdown


def build_context(config: dict, fixtures_dir: str | None = None) -> BriefContext:
    timezone = config.get('timezone', 'UTC')
    owner_name = config.get('owner_name', 'User')

    gmail, gmail_cov = load_gmail(get_section(config, 'gmail'), fixtures_dir=fixtures_dir)
    calendar, cal_cov = load_calendar(get_section(config, 'calendar'), fixtures_dir=fixtures_dir)
    notes, notes_cov = load_notes(get_section(config, 'notes'), fixtures_dir=fixtures_dir)
    slack, slack_cov = load_slack(get_section(config, 'slack'), fixtures_dir=fixtures_dir)
    linear, linear_cov = load_linear(get_section(config, 'linear'), fixtures_dir=fixtures_dir)

    return BriefContext(
        owner_name=owner_name,
        generated_at=datetime.now(ZoneInfo(timezone)),
        timezone=timezone,
        gmail=gmail,
        calendar=calendar,
        notes=notes,
        slack=slack,
        linear=linear,
        coverage=[gmail_cov, cal_cov, notes_cov, slack_cov, linear_cov],
    )


def generate_markdown(config: dict, fixtures_dir: str | None = None) -> str:
    context = build_context(config, fixtures_dir=fixtures_dir)
    return render_markdown(context)
