import io
import json
import logging
import sys

import structlog

from flight.logs import logger as logger_module


def test_configured_log_level_defaults_to_info(monkeypatch):
    monkeypatch.setattr(
        logger_module.env,
        "str",
        lambda _name, default=None: default,
    )

    assert logger_module._configured_log_level() == "INFO"


def test_configured_log_level_rejects_unknown_level(monkeypatch):
    monkeypatch.setattr(
        logger_module.env,
        "str",
        lambda _name, default=None: "verbose",
    )

    try:
        logger_module._configured_log_level()
    except ValueError as exc:
        assert 'Invalid LOG_LEVEL "VERBOSE"' in str(exc)
    else:
        raise AssertionError("Expected an invalid log level to raise")


def test_make_structlog_emits_sorted_json(monkeypatch):
    output = io.StringIO()
    monkeypatch.setattr(sys, "stdout", output)
    monkeypatch.setattr(logger_module.env, "str", lambda _name, default=None: "INFO")
    monkeypatch.setattr(
        logger_module.Environment,
        "app_env_production",
        lambda: True,
    )

    logger_module.make_structlog()
    structlog.get_logger("test").info("webhook_request_started", request_id="req-123")

    record = json.loads(output.getvalue())
    assert record["event"] == "webhook_request_started"
    assert record["evt.name"] == "webhook_request_started"
    assert record["request_id"] == "req-123"
    assert record["level"] == "info"


def test_httpx_info_logs_are_suppressed(monkeypatch):
    output = io.StringIO()
    monkeypatch.setattr(sys, "stdout", output)
    monkeypatch.setattr(logger_module.env, "str", lambda _name, default=None: "INFO")
    monkeypatch.setattr(
        logger_module.Environment,
        "app_env_production",
        lambda: True,
    )

    logger_module.make_structlog()
    logging.getLogger("httpx").info("HTTP Request: POST https://example.com")

    assert output.getvalue() == ""


def test_httpx_warning_uses_structured_formatter(monkeypatch):
    output = io.StringIO()
    monkeypatch.setattr(sys, "stdout", output)
    monkeypatch.setattr(logger_module.env, "str", lambda _name, default=None: "INFO")
    monkeypatch.setattr(
        logger_module.Environment,
        "app_env_production",
        lambda: True,
    )

    logger_module.make_structlog()
    logging.getLogger("httpx").warning(
        "httpx transport warning",
        extra={"status_code": 503},
    )

    record = json.loads(output.getvalue())
    assert record["event"] == "httpx transport warning"
    assert record["evt.name"] == "httpx transport warning"
    assert record["logger"] == "httpx"
    assert record["level"] == "warning"
    assert record["status_code"] == 503
