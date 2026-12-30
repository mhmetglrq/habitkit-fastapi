import json
import logging
import time
import traceback
from types import SimpleNamespace
from typing import Any

import httpx2
import pytest
from openai import APIConnectionError, AuthenticationError
from openai.types.moderation import Categories
from pydantic import BaseModel

from app.llm.client import LLMError
from app.llm.moderation import OpenAIModerationClient
from app.llm.openai_client import OpenAICompatibleClient

REQUEST = httpx2.Request("POST", "http://test")
MESSAGES = [{"role": "user", "content": "secret goal"}]


class Answer(BaseModel):
    value: int


def make_client(monkeypatch, *results, **kwargs) -> tuple[OpenAICompatibleClient, list]:
    """A client whose SDK call yields the given results in turn (the last one repeats)."""
    client = OpenAICompatibleClient(
        "http://test", "key", "model", retry_delay=0, **kwargs
    )
    calls: list[dict[str, Any]] = []

    def create(**call):
        calls.append(call)
        result = results[min(len(calls), len(results)) - 1]
        if callable(result):
            result = result()
        if isinstance(result, Exception):
            raise result
        message = SimpleNamespace(content=result)
        return SimpleNamespace(choices=[SimpleNamespace(message=message)])

    monkeypatch.setattr(client._client.chat.completions, "create", create)
    return client, calls


def test_sdk_retries_are_off():
    assert OpenAICompatibleClient("http://t", "k", "m")._client.max_retries == 0
    assert OpenAIModerationClient("k", "m")._client.max_retries == 0


def test_invalid_output_is_retried(monkeypatch):
    client, calls = make_client(monkeypatch, "nope", '<think>x</think>{"value": 1}')

    assert client.generate_structured(MESSAGES, Answer).value == 1
    assert len(calls) == 2


def test_connection_error_is_retried(monkeypatch):
    client, calls = make_client(
        monkeypatch, APIConnectionError(request=REQUEST), '{"value": 1}'
    )

    assert client.generate_structured(MESSAGES, Answer).value == 1
    assert len(calls) == 2


def test_permanent_error_is_not_retried(monkeypatch):
    error = AuthenticationError(
        "bad key", response=httpx2.Response(401, request=REQUEST), body=None
    )
    client, calls = make_client(monkeypatch, error)

    with pytest.raises(LLMError):
        client.generate_structured(MESSAGES, Answer)
    assert len(calls) == 1


def test_all_attempts_share_one_deadline(monkeypatch):
    def hang():
        time.sleep(0.6)
        return '{"value": 1}'

    client, calls = make_client(
        monkeypatch, hang, timeout=0.2, total_timeout=0.3, max_retries=5
    )

    start = time.monotonic()
    with pytest.raises(LLMError):
        client.generate_structured(MESSAGES, Answer)

    assert time.monotonic() - start < 0.5
    assert len(calls) == 2
    assert calls[0]["timeout"] == pytest.approx(0.2)
    assert calls[1]["timeout"] <= 0.1


def test_model_output_is_not_in_logs_or_errors(monkeypatch, caplog):
    caplog.set_level(logging.DEBUG)
    client, _ = make_client(monkeypatch, json.dumps({"value": "secret output"}))

    with pytest.raises(LLMError) as error:
        client.generate_structured(MESSAGES, Answer)

    assert "ValidationError" in caplog.text
    trace = "".join(traceback.format_exception(error.value))
    assert "secret" not in caplog.text + trace


@pytest.mark.parametrize(
    ("category", "expected"),
    [
        ("self-harm", True),
        ("self-harm/intent", True),
        ("violence", False),
        ("illicit/violent", True),
        ("harassment/threatening", True),
        ("sexual", False),
        (None, False),
    ],
)
def test_moderation_categories(monkeypatch, category, expected):
    names = [f.alias or n for n, f in Categories.model_fields.items()]
    categories = {name: name == category for name in names}
    result = SimpleNamespace(categories=Categories.model_validate(categories))
    clean = SimpleNamespace(
        categories=Categories.model_validate(dict.fromkeys(names, False))
    )
    client = OpenAIModerationClient("key", "model")
    monkeypatch.setattr(
        client._client.moderations, "create", lambda **_: SimpleNamespace(results=[clean, result])
    )

    assert client.needs_support(["text"]) is expected


def test_moderation_error_becomes_llm_error(monkeypatch):
    def create(**_):
        raise APIConnectionError(request=REQUEST)

    client = OpenAIModerationClient("key", "model")
    monkeypatch.setattr(client._client.moderations, "create", create)

    with pytest.raises(LLMError):
        client.needs_support(["text"])
