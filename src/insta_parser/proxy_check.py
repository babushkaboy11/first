from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import requests


@dataclass(frozen=True)
class ProxyCheckResult:
    proxy: str
    ok: bool
    ip: Optional[str] = None
    country: Optional[str] = None
    region: Optional[str] = None
    city: Optional[str] = None
    error: Optional[str] = None


def check_proxy(proxy: str, timeout_s: int = 10) -> ProxyCheckResult:
    proxies = {"http": proxy, "https": proxy}
    try:
        response = requests.get("https://ipapi.co/json/", proxies=proxies, timeout=timeout_s)
        response.raise_for_status()
        payload = response.json()
        return ProxyCheckResult(
            proxy=proxy,
            ok=True,
            ip=payload.get("ip"),
            country=payload.get("country_name"),
            region=payload.get("region"),
            city=payload.get("city"),
        )
    except requests.RequestException as exc:
        return ProxyCheckResult(proxy=proxy, ok=False, error=str(exc))
