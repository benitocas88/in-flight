import json

import httpx
import pytest

from flight.utils import http as http_module


@pytest.mark.parametrize(
    ("meta", "receiver", "error"),
    [
        ({"request_id": 123}, {"url": "https://example.com/webhook"}, "must be a string"),
        ({"request_id": "request-123"}, {"url": None}, "must be a string"),
        (
            {"request_id": "request-123"},
            {"url": "https://example.com/webhook", "auth": {"key": "Authorization"}},
            "must contain string",
        ),
    ],
)
def test_http_client_rejects_invalid_configuration(meta, receiver, error):
    with pytest.raises(TypeError, match=error):
        http_module.HttpClient(meta, receiver)


def test_http_client_posts_json_with_request_and_auth_headers(monkeypatch):
    seen_requests = []

    def handle_request(request):
        seen_requests.append(request)
        return httpx.Response(200, json={"accepted": True})

    transport = httpx.MockTransport(handle_request)
    monkeypatch.setattr(
        http_module,
        "Client",
        lambda **kwargs: httpx.Client(transport=transport, **kwargs),
    )
    client = http_module.HttpClient(
        {"request_id": "request-123"},
        {
            "url": "https://example.com/webhook",
            "auth": {"key": "Authorization", "value": "Bearer token"},
        },
    )

    assert client.post({"event": "created"}) == (True, 200)

    request = seen_requests[0]
    assert request.headers["X-Request-Id"] == "request-123"
    assert request.headers["Authorization"] == "Bearer token"
    assert json.loads(request.content) == {"event": "created"}
