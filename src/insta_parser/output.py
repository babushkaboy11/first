from pathlib import Path
from typing import Iterable, Sequence

from openpyxl import Workbook

from .models import Collaborator, ContactInfo, Profile, TaggedUser


def _write_profiles(ws, rows: Iterable[Profile]) -> None:
    ws.append(["username", "full_name", "biography", "followers", "following"])
    for row in rows:
        ws.append(
            [
                row.username,
                row.full_name,
                row.biography,
                row.followers_count,
                row.following_count,
            ]
        )


def _write_collaborators(ws, rows: Iterable[Collaborator]) -> None:
    ws.append(["username", "post_id", "post_url", "source"])
    for row in rows:
        ws.append([row.username, row.post_id, row.post_url, row.source])


def _write_tagged(ws, rows: Iterable[TaggedUser]) -> None:
    ws.append(["username", "post_id", "post_url", "source"])
    for row in rows:
        ws.append([row.username, row.post_id, row.post_url, row.source])


def _write_contacts(ws, rows: Iterable[ContactInfo]) -> None:
    ws.append(["username", "email", "phone", "source"])
    for row in rows:
        ws.append([row.username, row.email, row.phone, row.source])


def write_excel(
    output_path: str,
    followers: Sequence[Profile],
    following: Sequence[Profile],
    collaborators: Sequence[Collaborator],
    tagged_users: Sequence[TaggedUser],
    contacts: Sequence[ContactInfo],
) -> None:
    wb = Workbook()
    ws_followers = wb.active
    ws_followers.title = "followers"
    _write_profiles(ws_followers, followers)

    ws_following = wb.create_sheet("following")
    _write_profiles(ws_following, following)

    ws_collab = wb.create_sheet("collaborators")
    _write_collaborators(ws_collab, collaborators)

    ws_tagged = wb.create_sheet("tagged_users")
    _write_tagged(ws_tagged, tagged_users)

    ws_contacts = wb.create_sheet("contacts")
    _write_contacts(ws_contacts, contacts)

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    wb.save(output_path)
