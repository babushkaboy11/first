from dataclasses import dataclass, field
from typing import Optional


@dataclass(frozen=True)
class Profile:
    username: str
    full_name: Optional[str] = None
    biography: Optional[str] = None
    followers_count: Optional[int] = None
    following_count: Optional[int] = None


@dataclass(frozen=True)
class Tag:
    value: str


@dataclass(frozen=True)
class Post:
    id: str
    url: str
    caption: Optional[str] = None


@dataclass(frozen=True)
class Collaborator:
    username: str
    post_id: str
    post_url: str
    source: str = "post_collaborator"


@dataclass(frozen=True)
class TaggedUser:
    username: str
    post_id: str
    post_url: str
    source: str = "caption_tag"


@dataclass(frozen=True)
class ContactInfo:
    username: str
    email: Optional[str] = None
    phone: Optional[str] = None
    source: str = "contact"


@dataclass
class ParseResult:
    profile: Profile
    followers: list[Profile] = field(default_factory=list)
    following: list[Profile] = field(default_factory=list)
    collaborators: list[Collaborator] = field(default_factory=list)
    tagged_users: list[TaggedUser] = field(default_factory=list)
    contacts: list[ContactInfo] = field(default_factory=list)
