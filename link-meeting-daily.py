#!/usr/bin/env python3
"""Link meeting notes into the matching _Daily note.

Usage:
  ./link-meeting-daily.py --all              # process every note in _Meetings/
  ./link-meeting-daily.py <file.md> [...]    # process specific meeting note(s)

For each meeting note (filename starting with YYYY-MM-DD), adds a [[wikilink]]
to the meeting under a "## Meetings" section in the matching _Daily/YYYY-MM-DD.md
note. Creates the daily note from Vorlagen/main.md if it doesn't exist yet.
"""
import re
import sys
from pathlib import Path

VAULT = Path(__file__).resolve().parent
MEETINGS_DIR = VAULT / "_Meetings"
DAILY_DIR = VAULT / "_Daily"
TEMPLATE_FILE = VAULT / "Vorlagen" / "main.md"

DATE_RE = re.compile(r'^(\d{4}-\d{2}-\d{2})')


def get_or_create_daily(date_str):
    path = DAILY_DIR / f"{date_str}.md"
    if path.exists():
        return path, False
    template = TEMPLATE_FILE.read_text(encoding='utf-8')
    y, m, d = date_str.split('-')
    content = template.replace('{{date:YYYY.MM.DD}}', f"{y}.{m}.{d}")
    path.write_text(content, encoding='utf-8')
    return path, True


def add_link(daily_path, meeting_stem):
    text = daily_path.read_text(encoding='utf-8')
    link = f"- [[{meeting_stem}]]"
    if link in text:
        return False
    if '## Meetings\n' in text:
        text = text.replace('## Meetings\n', f'## Meetings\n{link}\n', 1)
    elif '## Notizen\n' in text:
        text = text.replace('## Notizen\n', f'## Meetings\n{link}\n\n## Notizen\n', 1)
    else:
        text = text.rstrip('\n') + f"\n\n## Meetings\n{link}\n"
    daily_path.write_text(text, encoding='utf-8')
    return True


def main():
    args = sys.argv[1:]
    if args and args[0] == '--all':
        files = sorted(MEETINGS_DIR.glob('*.md'))
    elif args:
        files = [Path(a) for a in args]
    else:
        print("Usage: link-meeting-daily.py --all | <file.md> [...]", file=sys.stderr)
        sys.exit(1)

    created, linked, skipped = [], [], []

    for f in files:
        if not f.exists() or f.name.upper() == 'README.MD':
            continue
        m = DATE_RE.match(f.stem)
        if not m:
            skipped.append(f.name)
            continue
        daily_path, was_new = get_or_create_daily(m.group(1))
        if was_new:
            created.append(daily_path.name)
        if add_link(daily_path, f.stem):
            linked.append(f"{daily_path.name} -> {f.name}")

    if created:
        print("Neu angelegt:")
        for c in created:
            print(f"  {c}")
    if linked:
        print("Verknüpft:")
        for l in linked:
            print(f"  {l}")
    if skipped:
        print("Übersprungen (kein Datum im Dateinamen):")
        for s in skipped:
            print(f"  {s}")


if __name__ == '__main__':
    main()
