from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Sequence

from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn

from .config import ParserConfig, UserAgentMode
from .models import Collaborator, ContactInfo, Profile, TaggedUser
from .output import write_excel
from .provider import InstagramProvider, LoginCredentials
from .state import ParserState


@dataclass
class ParserInput:
    usernames: Sequence[str]


class InstagramParser:
    def __init__(self, config: ParserConfig, provider: InstagramProvider | None = None) -> None:
        self.config = config
        self.provider = provider or InstagramProvider(config)

    def login(self, username: str, password: str) -> None:
        credentials = LoginCredentials(username=username, password=password)
        self.provider.login(credentials)

    def _filter_keywords(self, usernames: Iterable[str]) -> list[str]:
        if not self.config.keywords:
            return list(usernames)
        keywords = {kw.lower() for kw in self.config.keywords}
        return [u for u in usernames if any(kw in u.lower() for kw in keywords)]

    def parse(self, parser_input: ParserInput, output_path: str, resume: bool = False) -> None:
        state = ParserState.load(self.config.state_file) if resume else ParserState()
        followers: list[Profile] = []
        following: list[Profile] = []
        collaborators: list[Collaborator] = []
        tagged_users: list[TaggedUser] = []
        contacts: list[ContactInfo] = []
        stages = ["followers", "following", "contacts", "posts"]

        progress = Progress(
            SpinnerColumn(),
            TextColumn("{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
        )

        with progress:
            task = progress.add_task("Parsing inputs", total=len(parser_input.usernames))
            for index in range(state.input_index, len(parser_input.usernames)):
                username = parser_input.usernames[index]
                stage_start = state.stage_index if index == state.input_index else 0

                for stage_index in range(stage_start, len(stages)):
                    stage = stages[stage_index]
                    state.stage_index = stage_index
                    state.save(self.config.state_file)

                    if stage == "followers":
                        progress.update(task, description=f"Followers for {username}")
                        followers.extend(self.provider.fetch_followers(username))
                    elif stage == "following":
                        progress.update(task, description=f"Following for {username}")
                        following.extend(self.provider.fetch_following(username))
                    elif stage == "contacts":
                        progress.update(task, description=f"Contacts for {username}")
                        self.provider.switch_user_agent(UserAgentMode.MOBILE)
                        contacts.extend(self.provider.fetch_contacts(username))
                        self.provider.switch_user_agent(self.config.user_agent_mode)
                    elif stage == "posts":
                        progress.update(task, description=f"Posts for {username}")
                        self.provider.switch_user_agent(UserAgentMode.DESKTOP)
                        posts = list(self.provider.fetch_posts(username))
                        start_index = min(state.post_index, len(posts))
                        for post_index, post in enumerate(posts[start_index:], start=start_index):
                            state.post_index = post_index
                            state.save(self.config.state_file)
                            progress.update(task, description=f"Collaborators for {username}")
                            collaborators.extend(self.provider.fetch_post_collaborators(post))

                            progress.update(task, description=f"Tagged users for {username}")
                            tagged_users.extend(self.provider.fetch_tagged_users_from_caption(post))

                        self.provider.switch_user_agent(self.config.user_agent_mode)
                        state.post_index = 0
                        state.save(self.config.state_file)

                state.input_index = index + 1
                state.reset_stage()
                state.save(self.config.state_file)
                progress.advance(task)

        collaborators = [
            collaborator
            for collaborator in collaborators
            if collaborator.username in self._filter_keywords([collaborator.username])
        ]
        tagged_users = [
            tagged
            for tagged in tagged_users
            if tagged.username in self._filter_keywords([tagged.username])
        ]

        write_excel(
            output_path,
            followers=followers,
            following=following,
            collaborators=collaborators,
            tagged_users=tagged_users,
            contacts=contacts,
        )
