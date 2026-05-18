from __future__ import annotations

import argparse
from pathlib import Path

from .config import load_config
from .orchestrator import generate_markdown


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description='Generate a morning prep brief.')
    parser.add_argument('--config', required=True, help='Path to TOML config file')
    parser.add_argument('--output', help='Override output path')
    parser.add_argument('--fixtures', help='Fixture directory for demo mode')
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    config = load_config(args.config)
    markdown = generate_markdown(config, fixtures_dir=args.fixtures)
    output_path = Path(args.output or config.get('output_path', 'output/morning-brief.md'))
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(markdown)
    print(f'Wrote brief to {output_path}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
