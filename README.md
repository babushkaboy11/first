# Instagram Parser (scaffold)

This project provides a **scaffold** for building an Instagram parser with:

- Proxy mode
- User-agent mode (mobile/desktop)
- Fingerprint-aware headers
- Parsing followers, following, post collaborators, tagged users in captions, and contact info
- Keyword/tag filtering
- Excel output
- Resume/checkpoint support
- CLI progress widgets

> ⚠️ **Note:** This is a framework with clear extension points. You must implement the
> actual Instagram HTTP endpoints, authentication flow, and HTML/JSON parsing in
> the provider layer (`InstagramProvider`). Always comply with Instagram terms and
> local laws.

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .

python -m insta_parser.cli \
  --input users.txt extra_users.txt \
  --output output.xlsx \
  --keywords marketing,sales \
  --resume
```

### UI (Streamlit)

```bash
streamlit run src/insta_parser/ui.py
```

## Inputs

- `--input` should be one or more text files containing Instagram usernames or URLs (one per line).
- `--keywords` is a comma-separated list used to filter tagged users and collaborators.

## Output

The parser writes an Excel file with separate sheets for:

- `followers`
- `following`
- `collaborators`
- `tagged_users`
- `contacts`

## Resume/Checkpoint

State is stored in a JSON file (default: `.parser_state.json`). If the run is
interrupted, re-run with `--resume` to continue.

The parser switches to a mobile user-agent for contact extraction and a desktop
user-agent for post traversal by default.

## UI features

The Streamlit UI includes:

- Minimalist gray theme with rounded controls.
- Tabs for **Start**, **Accounts**, **Sources**, and **Results**.
- Proxy checks with region metadata via `ipapi.co`.
- Optional loading of public proxy and user-agent lists.
- Target input panel for parser goals and a live log panel for run status.

## Extending

Implement provider methods in `src/insta_parser/provider.py`:

- `login()`
- `fetch_followers()`
- `fetch_following()`
- `fetch_contacts()`
- `fetch_post_collaborators()`
- `fetch_tagged_users_from_caption()`

These methods should return structured data defined in `src/insta_parser/models.py`.

## Research notes

See `docs/RESEARCH.md` for a lightweight review of public GitHub parser projects and
the architectural patterns incorporated into this scaffold (session reuse, rate
limiting, pagination cursors, UA switching, and checkpointing).
