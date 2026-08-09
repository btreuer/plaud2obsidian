# plaud-import.sh

Imports Plaud summaries as Markdown notes into this vault's `_Meetings/` folder.

## Prerequisites

### 1. Install the Plaud CLI

```bash
npm install -g @plaud-ai/cli
```

### 2. Authenticate

```bash
plaud login
```

A browser window opens for sign-in. The token is saved automatically and persists.

Verify sign-in:

```bash
plaud me
```

## Usage

```bash
./plaud-import.sh              # last 7 days (default)
./plaud-import.sh --days 14   # last 14 days
./plaud-import.sh --days 1    # today only
```

## Behavior

- Creates one file per Plaud recording following the pattern `YYYY-MM-DD Title.md` in `_Meetings/`
- Adds YAML frontmatter: `date`, `source: plaud`, `plaud_id`, `tags: [meeting]`
- Files that already exist are skipped — the script is idempotent and can be run as often as you like
- Tasks in the summaries (`- [ ]`) are picked up automatically by the obsidian-tasks plugin
