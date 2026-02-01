# Public GitHub Instagram parser patterns (lightweight review)

Below is a lightweight review of several public GitHub projects and the
architectural patterns they use. This is **not** code reuse—just a summary of
common approaches to inform the scaffold design.

## Repositories sampled

- **huaying/instagram-crawler** — Selenium/Chromedriver-based crawler with login
  credentials supplied via config. The README emphasizes that the site can
  change and break scraping logic, and uses a browser automation stack.
- **meetmangukiya/instagram-scraper** — A requests/HTML parsing scraper with a
  library-style API for tags, returning captions, hashtags, and mentions.
- **th3unkn0n/osi.ig** — OSINT-style tooling; README notes that Instagram
  responses can shift from JSON to HTML and that login-free scraping can break.

## Patterns observed

1. **Session reuse and authentication**: Projects typically keep a session or
   browser context around for all requests and treat login as a prerequisite for
   stable data access.
2. **HTML/JSON variability**: Projects document that Instagram changes response
   shapes (HTML vs JSON) and this breaks parsers; robust parsing layers are
   needed.
3. **Different transport layers**: Some projects rely on browser automation
   (Selenium/Chromedriver) while others are purely `requests` + HTML/JSON
   parsing.
4. **Tag/mention extraction**: Tag-focused scrapers expose mentions/hashtags as
   first-class outputs.

## How these patterns are included in the scaffold

- **Provider abstraction** (`InstagramProvider`) isolates HTTP/automation logic
  so it can be swapped between `requests`-style scraping and browser automation
  if needed.
- **Explicit login hook** and **session reuse** are built-in and required for
  real implementations.
- **User-agent switching** (mobile for contacts, desktop for posts) and
  **checkpointing** are first-class to handle long-running jobs and breakpoints.
- **Tag/mention extraction** is modeled as `TaggedUser` and `Collaborator`
  outputs.
