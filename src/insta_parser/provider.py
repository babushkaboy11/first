from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Iterable, Optional

import requests

from .config import ParserConfig, UserAgentMode
from .models import Collaborator, ContactInfo, Post, Profile, TaggedUser


@dataclass
class LoginCredentials:
    username: str
    password: str


class InstagramProvider:
    """Provider responsible for network calls and HTML/JSON parsing.

    Implement these methods with the real Instagram endpoints and parsing logic.
    """

    def __init__(self, config: ParserConfig) -> None:
        self.config = config
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": config.user_agent(),
                **config.fingerprint.as_headers(),
            }
        )
        if config.proxy.enabled:
            self.session.proxies.update(config.proxy.as_requests_proxy())

    def _rate_limit(self) -> None:
        time.sleep(self.config.rate_limit_s)

    def login(self, credentials: LoginCredentials) -> None:
        """Authenticate into Instagram using provided credentials."""
        raise NotImplementedError("Implement Instagram login flow here.")

    def fetch_followers(self, username: str) -> Iterable[Profile]:
        raise NotImplementedError("Implement followers fetching here.")

    def fetch_following(self, username: str) -> Iterable[Profile]:
        raise NotImplementedError("Implement following fetching here.")

    def fetch_posts(self, username: str) -> Iterable[Post]:
        raise NotImplementedError("Implement post listing here.")

    def fetch_contacts(self, username: str) -> Iterable[ContactInfo]:
        """Fetch contact info (email/phone) using the mobile user-agent."""
        raise NotImplementedError("Implement contact extraction here.")

    def fetch_post_collaborators(self, post: Post) -> Iterable[Collaborator]:
        raise NotImplementedError("Implement collaborator parsing here.")

    def fetch_tagged_users_from_caption(self, post: Post) -> Iterable[TaggedUser]:
        raise NotImplementedError("Implement tagged user parsing here.")

    def switch_user_agent(self, mode: UserAgentMode) -> None:
        self.session.headers["User-Agent"] = (
            self.config.user_agent()
            if mode == self.config.user_agent_mode
            else ParserConfig(user_agent_mode=mode).user_agent()
        )
