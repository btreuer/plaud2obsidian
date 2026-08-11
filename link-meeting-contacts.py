#!/usr/bin/env python3
"""Extract Teilnehmende from meeting notes, create/link contact notes in 11_Kontakte/.

Usage:
  ./link-meeting-contacts.py --all              # process every note in _Meetings/
  ./link-meeting-contacts.py <file.md> [...]     # process specific meeting note(s)

For each "Teilnehmende:" line (comma- or [bracket]-separated, optional leading
"> "), identified names get turned into [[Wikilinks]] and get a contact note
in 11_Kontakte/ (created if missing, otherwise a backlink to the meeting is
appended). "Speaker N" placeholders are left as plain text. A bare first name
(e.g. "Astrid") is matched against a full name mentioned elsewhere (existing
contact or another meeting in the same run), e.g. "Astrid Krenn".
"""
import re
import sys
from pathlib import Path
from datetime import date

VAULT = Path(__file__).resolve().parent
MEETINGS_DIR = VAULT / "_Meetings"
CONTACTS_DIR = VAULT / "11_Kontakte"
INDEX_FILE = CONTACTS_DIR / "_Index.md"

TEILNEHMENDE_RE = re.compile(r'^(>?\s*Teilnehmende:\s*)(.+)$')
BRACKET_RE = re.compile(r'\[([^\]]+)\]')
SPEAKER_RE = re.compile(r'^Speaker\s+\d+$', re.IGNORECASE)

warnings = []
new_contacts = set()
resolved_cache = {}  # lowercase display name -> Path


def strip_brackets(s):
    return re.sub(r'^\[+|\]+$', '', s.strip())


def parse_tokens(rest):
    if '[' in rest and '[[' not in rest:
        # legacy chip format: [Name] [Name] ...
        tokens = BRACKET_RE.findall(rest)
    else:
        # plain comma-separated, or our own rewritten "[[Name]], [[Name]], Speaker N" format
        tokens = [strip_brackets(t) for t in rest.split(',')]
    return [t.strip().rstrip('.') for t in tokens if t.strip()]


def existing_contact_names():
    names = []
    for f in CONTACTS_DIR.glob('*.md'):
        if f.name.startswith('_') or f.name.upper() == 'README.MD':
            continue
        names.append(f.stem)
    return names


def build_first_token_map(names):
    m = {}
    for n in names:
        key = n.split()[0].lower()
        m.setdefault(key, []).append(n)
    return m


def resolve(name, existing_names, existing_first_token, run_full_names):
    if ' ' in name:
        for n in existing_names:
            if n.lower() == name.lower():
                return n
        return name
    key = name.lower()
    candidates = existing_first_token.get(key, [])
    if len(candidates) == 1:
        return candidates[0]
    run_candidates = sorted({n for n in run_full_names if n.split()[0].lower() == key})
    if len(run_candidates) == 1:
        return run_candidates[0]
    warnings.append(f"'{name}': keine eindeutige Übereinstimmung, als eigener Kontakt angelegt")
    return name


def create_contact(display, path, today):
    content = f"""# {display}

**Kategorie:** Geschäftlich

---

## Meetings

---

**Erstellt am:** {today}
**Zuletzt aktualisiert:** {today}
"""
    path.write_text(content, encoding='utf-8')


def add_meeting_link(path, meeting_stem, today):
    text = path.read_text(encoding='utf-8')
    link = f"- [[{meeting_stem}]]"
    if link in text:
        return False
    if '## Meetings\n' in text:
        text = text.replace('## Meetings\n', f'## Meetings\n{link}\n', 1)
    else:
        text = text.rstrip('\n') + f"\n\n---\n\n## Meetings\n{link}\n"
    text = re.sub(r'\*\*Zuletzt aktualisiert:\*\* .*', f'**Zuletzt aktualisiert:** {today}', text)
    path.write_text(text, encoding='utf-8')
    return True


def get_or_create_contact(display, today):
    key = display.lower()
    if key in resolved_cache:
        return resolved_cache[key]
    for f in CONTACTS_DIR.glob('*.md'):
        if f.stem.lower() == key:
            resolved_cache[key] = f
            return f
    path = CONTACTS_DIR / f"{display}.md"
    create_contact(display, path, today)
    new_contacts.add(display)
    resolved_cache[key] = path
    return path


def update_index(added):
    if not added:
        return
    text = INDEX_FILE.read_text(encoding='utf-8')
    to_add = [d for d in sorted(added) if f"[[{d}]]" not in text]
    if not to_add:
        return
    marker = '## Geschäftliche Kontakte\n'
    idx = text.find(marker)
    lines = '\n'.join(f"- [[{d}]]" for d in to_add)
    if idx == -1:
        text = text.rstrip('\n') + f"\n\n{marker}{lines}\n"
    else:
        insert_at = idx + len(marker)
        text = text[:insert_at] + lines + '\n' + text[insert_at:]
    INDEX_FILE.write_text(text, encoding='utf-8')


def process_file(path, existing_names, existing_first_token, run_full_names, today):
    text = path.read_text(encoding='utf-8')
    lines = text.splitlines()
    changed = False
    for i, line in enumerate(lines):
        m = TEILNEHMENDE_RE.match(line)
        if not m:
            continue
        prefix, rest = m.group(1), m.group(2)
        tokens = parse_tokens(rest)
        if not tokens:
            continue
        rendered = []
        for tok in tokens:
            if SPEAKER_RE.match(tok):
                rendered.append(tok)
                continue
            display = resolve(tok, existing_names, existing_first_token, run_full_names)
            cpath = get_or_create_contact(display, today)
            add_meeting_link(cpath, path.stem, today)
            rendered.append(f"[[{display}]]")
        lines[i] = prefix + ', '.join(rendered)
        changed = True
    if changed:
        path.write_text('\n'.join(lines) + ('\n' if text.endswith('\n') else ''), encoding='utf-8')
    return changed


def main():
    args = sys.argv[1:]
    if args and args[0] == '--all':
        files = sorted(MEETINGS_DIR.glob('*.md'))
    elif args:
        files = [Path(a) for a in args]
    else:
        print("Usage: link-meeting-contacts.py --all | <file.md> [...]", file=sys.stderr)
        sys.exit(1)

    today = date.today().isoformat()
    existing_names = existing_contact_names()
    existing_first_token = build_first_token_map(existing_names)

    # collect every full-name mention across all target files, so bare first
    # names (e.g. "Astrid") can resolve to a full name mentioned in a
    # sibling meeting within the same run.
    run_full_names = set()
    for f in files:
        if not f.exists():
            continue
        for line in f.read_text(encoding='utf-8').splitlines():
            m = TEILNEHMENDE_RE.match(line)
            if not m:
                continue
            for tok in parse_tokens(m.group(2)):
                if ' ' in tok and not SPEAKER_RE.match(tok):
                    run_full_names.add(tok)

    changed_files = []
    for f in files:
        if not f.exists():
            print(f"Warnung: {f} nicht gefunden, übersprungen.", file=sys.stderr)
            continue
        if process_file(f, existing_names, existing_first_token, run_full_names, today):
            changed_files.append(f.name)

    update_index(new_contacts)

    if changed_files:
        print("Verknüpft:")
        for f in changed_files:
            print(f"  {f}")
    if new_contacts:
        print("Neue Kontakte angelegt:")
        for c in sorted(new_contacts):
            print(f"  {c}")
    if warnings:
        print("Bitte manuell prüfen:")
        for w in warnings:
            print(f"  {w}")


if __name__ == '__main__':
    main()
