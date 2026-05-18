from morning_prep_orchestrator.config import load_config
from morning_prep_orchestrator.orchestrator import generate_markdown


def test_generate_markdown_from_fixtures_contains_expected_sections():
    config = load_config('examples/config.example.toml')
    markdown = generate_markdown(config, fixtures_dir='tests/fixtures')
    assert '# Morning Prep Brief' in markdown
    assert "## Today's Priority" in markdown
    assert 'Need revised deck before 11am' in markdown
    assert 'Partner sync' in markdown
    assert 'send revised partner deck' in markdown
    assert '**slack**: skipped' in markdown.lower()
