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
- Participants (line `Teilnehmende: ...`, comma- or `[bracket]`-separated) are automatically linked via `link-meeting-contacts.py`: known names become `[[wikilinks]]`, new people get a contact note in `11_Kontakte/`, and `_Index.md` is updated. Unidentified `Speaker N` entries are left as-is. Can be run manually against existing notes with `./link-meeting-contacts.py --all`
- Each meeting is also linked into its matching `_Daily/YYYY-MM-DD.md` note via `link-meeting-daily.py` (created from `Vorlagen/main.md` if it doesn't exist yet). Can be run manually against existing notes with `./link-meeting-daily.py --all`
