from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Optional


class UserAgentMode(str, Enum):
    MOBILE = "mobile"
    DESKTOP = "desktop"


@dataclass(frozen=True)
class ProxyConfig:
    enabled: bool = False
    http: Optional[str] = None
    https: Optional[str] = None

    def as_requests_proxy(self) -> Dict[str, str]:
        proxies = {}
        if self.http:
            proxies["http"] = self.http
        if self.https:
            proxies["https"] = self.https
        return proxies


@dataclass(frozen=True)
class Fingerprint:
    locale: str = "en-US"
    timezone: str = "UTC"
    platform: str = "Linux"
    viewport: str = "1366x768"

    def as_headers(self) -> Dict[str, str]:
        return {
            "Accept-Language": self.locale,
            "X-Client-Timezone": self.timezone,
            "Sec-CH-UA-Platform": self.platform,
            "Viewport-Width": self.viewport.split("x")[0],
        }


@dataclass
class ParserConfig:
    user_agent_mode: UserAgentMode = UserAgentMode.MOBILE
    proxy: ProxyConfig = field(default_factory=ProxyConfig)
    fingerprint: Fingerprint = field(default_factory=Fingerprint)
    request_timeout_s: int = 30
    max_retries: int = 3
    rate_limit_s: float = 1.5
    state_file: str = ".parser_state.json"
    keywords: Optional[list[str]] = None

    def user_agent(self) -> str:
        if self.user_agent_mode == UserAgentMode.MOBILE:
            return (
                "Mozilla/5.0 (Linux; Android 10; SM-G975F) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36"
            )
        return (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 "
            "(KHTML, like Gecko) Version/17.2 Safari/605.1.15"
        )
