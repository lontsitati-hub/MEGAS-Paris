from __future__ import annotations

import json
import socket
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class IntegrationError(Exception):
    """Erreur expurgée : ne conserve jamais l’URL, les en-têtes ou le corps fournisseur."""

    def __init__(self, provider: str, code: str, status_code: int | None = None):
        self.provider = provider
        self.code = code
        self.status_code = status_code
        super().__init__(f"{provider}:{code}" + (f":{status_code}" if status_code else ""))


def request_bytes(
    provider: str,
    url: str,
    *,
    method: str = "GET",
    headers: dict[str, str] | None = None,
    payload: dict | None = None,
    timeout: float = 8.0,
    max_bytes: int = 5_000_000,
) -> tuple[bytes, str]:
    request_headers = {"Accept": "application/json", "User-Agent": "MEGA-PARIS/1.0"}
    if headers:
        request_headers.update(headers)
    data = None
    if payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        request_headers.setdefault("Content-Type", "application/json")
    request = Request(url, data=data, headers=request_headers, method=method)
    try:
        with urlopen(request, timeout=timeout) as response:
            body = response.read(max_bytes + 1)
            content_type = response.headers.get("Content-Type", "")
        if len(body) > max_bytes:
            raise IntegrationError(provider, "response_too_large")
        return body, content_type
    except HTTPError as error:
        status_code = error.code
        error.close()
        raise IntegrationError(provider, "http_error", status_code) from None
    except (socket.timeout, TimeoutError):
        raise IntegrationError(provider, "timeout") from None
    except URLError as error:
        reason = error.reason
        if isinstance(reason, (socket.timeout, TimeoutError)):
            raise IntegrationError(provider, "timeout") from None
        raise IntegrationError(provider, "network_error") from None
    except IntegrationError:
        raise
    except Exception:
        raise IntegrationError(provider, "network_error") from None


def request_json(
    provider: str,
    url: str,
    *,
    method: str = "GET",
    headers: dict[str, str] | None = None,
    payload: dict | None = None,
    timeout: float = 8.0,
) -> dict | list:
    body, _ = request_bytes(
        provider,
        url,
        method=method,
        headers=headers,
        payload=payload,
        timeout=timeout,
    )
    try:
        decoded = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise IntegrationError(provider, "invalid_json") from None
    if not isinstance(decoded, (dict, list)):
        raise IntegrationError(provider, "invalid_response")
    if isinstance(decoded, dict) and decoded.get("error"):
        raise IntegrationError(provider, "provider_error")
    return decoded
