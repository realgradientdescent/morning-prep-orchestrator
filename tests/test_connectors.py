import json

from morning_prep_orchestrator.connectors import load_linear, load_slack


class FakeResponse:
    def __init__(self, payload: dict):
        self.payload = payload

    def read(self):
        return json.dumps(self.payload).encode()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


def test_slack_api_error_payload_marks_coverage_skipped(monkeypatch):
    monkeypatch.setenv("SLACK_BOT_TOKEN", "test-token")

    def fake_urlopen(req, timeout=20):
        return FakeResponse({"ok": False, "error": "channel_not_found"})

    monkeypatch.setattr("morning_prep_orchestrator.connectors.request.urlopen", fake_urlopen)
    items, coverage = load_slack({"enabled": True, "mode": "api", "bot_token_env": "SLACK_BOT_TOKEN", "channels": ["C123"]})
    assert items == []
    assert coverage.included is False
    assert "channel_not_found" in coverage.reason


def test_linear_graphql_error_payload_marks_coverage_skipped(monkeypatch):
    monkeypatch.setenv("LINEAR_API_KEY", "test-token")

    def fake_urlopen(req, timeout=20):
        return FakeResponse({"errors": [{"message": "Unauthorized"}]})

    monkeypatch.setattr("morning_prep_orchestrator.connectors.request.urlopen", fake_urlopen)
    items, coverage = load_linear({"enabled": True, "mode": "api", "api_key_env": "LINEAR_API_KEY"})
    assert items == []
    assert coverage.included is False
    assert "Unauthorized" in coverage.reason
