from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import requests

DEFAULT_USER_AGENTS = [
    "Mozilla/5.0 (Linux; Android 10; SM-G975F) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_2 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Mobile/15E148 Safari/604.1",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15",
]

DEFAULT_FINGERPRINTS = [
    {
        "locale": "en-US",
        "timezone": "UTC",
        "platform": "Linux",
        "viewport": "1366x768",
    },
    {
        "locale": "ru-RU",
        "timezone": "Europe/Moscow",
        "platform": "Windows",
        "viewport": "1920x1080",
    },
]

DEFAULT_PROXIES = [
    "http://127.0.0.1:8080",
    "http://127.0.0.1:8888",
]


@dataclass(frozen=True)
class PublicSource:
    name: str
    url: str


PUBLIC_USER_AGENT_SOURCES = [
    PublicSource(
        name="user-agent-list",
        url="https://raw.githubusercontent.com/realpython/user-agent-list/master/user_agent_list.txt",
    ),
]

PUBLIC_PROXY_SOURCES = [
    PublicSource(
        name="proxy-list",
        url="https://raw.githubusercontent.com/clarketm/proxy-list/master/proxy-list-raw.txt",
    ),
]


def _download_lines(url: str, timeout_s: int = 10) -> list[str]:
    response = requests.get(url, timeout=timeout_s)
    response.raise_for_status()
    return [line.strip() for line in response.text.splitlines() if line.strip()]


def fetch_public_user_agents(limit: int = 50) -> list[str]:
    for source in PUBLIC_USER_AGENT_SOURCES:
        try:
            values = _download_lines(source.url)
            if values:
                return values[:limit]
        except requests.RequestException:
            continue
    return DEFAULT_USER_AGENTS[:limit]


def fetch_public_proxies(limit: int = 50) -> list[str]:
    for source in PUBLIC_PROXY_SOURCES:
        try:
            values = _download_lines(source.url)
            if values:
                return values[:limit]
        except requests.RequestException:
            continue
    return DEFAULT_PROXIES[:limit]


def fetch_public_fingerprints(limit: int = 20) -> list[dict]:
    return DEFAULT_FINGERPRINTS[:limit]
