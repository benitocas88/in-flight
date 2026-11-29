import json
from collections.abc import Mapping
from time import perf_counter
from typing import Any

from httpx import Client, HTTPStatusError, Response, TimeoutException
from structlog import get_logger

from flight.settings import base

logger = get_logger(__name__)

__version__ = "1.0.0"


class HttpClient:
    url: str
    client: Client

    def __init__(
        self,
        meta: Mapping[str, Any],
        receiver: Mapping[str, Any],
    ) -> None:
        url = receiver.get("url")
        if not isinstance(url, str):
            raise TypeError("receiver['url'] must be a string")
        self.url = url

        auth: dict[str, str] = {}
        credentials = receiver.get("auth")
        if credentials is not None:
            if not isinstance(credentials, Mapping):
                raise TypeError("receiver['auth'] must be a mapping")
            key = credentials.get("key")
            value = credentials.get("value")
            if not isinstance(key, str) or not isinstance(value, str):
                raise TypeError("receiver['auth'] must contain string key and value")
            auth[key] = value

        request_id = meta.get("request_id")
        if not isinstance(request_id, str):
            raise TypeError("meta['request_id'] must be a string")

        headers = {
            "Accept": "application/json",
            "User-Agent": f"in-flight-webhooks ({__version__})",
            "X-Request-Id": request_id,
            **auth,
        }

        self.client = Client(headers=headers)

    @staticmethod
    def __header_sanitizer(headers: Mapping[str, str]) -> dict[str, str]:
        protected_keys = [
            "authorization",
            "token",
            "secret",
            "password",
            "authentication",
        ]
        return {k: ("*" * 6) if k.lower() in protected_keys else v for k, v in headers.items()}

    def add_hook_response(self, response: Response, elapsed_time: float) -> None:
        logger.info(
            "webhook_request_sent",
            headers=self.__header_sanitizer(response.request.headers),
            url=response.url,
            request_body=response.request.content,
            outcome="success" if 200 <= response.status_code <= 299 else "failure",
            elapsed_time=elapsed_time,
        )

    def post(self, payload: dict[str, Any]) -> tuple[bool, int]:
        try:
            logger.info("webhook_request_started")
            started_at = perf_counter()
            response = self.client.post(
                url=self.url,
                json=payload,
                timeout=base.HTTP_REQUEST_TIMEOUT,
            )
            response.read()
            self.add_hook_response(response, perf_counter() - started_at)
            response.raise_for_status()
        except (HTTPStatusError, TimeoutException) as exc:
            logger.error("webhook_request_failed", exc_info=str(exc))
            raise
        else:
            try:
                json_response = response.json()
            except json.JSONDecodeError:
                json_response = None

            logger.info(
                "webhook_request_finished",
                status_code=response.status_code,
                json_response=json_response,
            )

            return True, response.status_code
        finally:
            self.client.close()


def webhook_dispatcher(
    meta: dict[str, Any],
    receiver: dict[str, Any],
    body: dict[str, Any],
) -> tuple[bool, int]:
    http = HttpClient(meta, receiver)
    return http.post(body)
