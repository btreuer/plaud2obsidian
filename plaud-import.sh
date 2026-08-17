#!/usr/bin/env bash
# plaud-import.sh — Import Plaud summaries as markdown into _Meetings/
#
# Usage:
#   ./plaud-import.sh              # last 7 days (default)
#   ./plaud-import.sh --days 14    # last 14 days
#   ./plaud-import.sh --days 1     # only today
#
# Skips recordings that already have a file in _Meetings/.

set -euo pipefail

VAULT_DIR="$(cd "$(dirname "$0")" && pwd)"
MEETINGS_DIR="$VAULT_DIR/_Meetings"
DAYS=7

# Parse --days argument
if [[ "${1:-}" == "--days" && -n "${2:-}" ]]; then
  DAYS="$2"
fi

echo "Fetching Plaud recordings from the last $DAYS day(s)..."
echo ""

# Fetch list; capture output/exit code separately so we can detect an
# expired/missing login (plaud CLI exits 2 for AUTH_FAILED) instead of
# silently producing an empty import.
status=0
recent_output=$(plaud recent --days "$DAYS" 2>&1) || status=$?
if [[ $status -ne 0 ]]; then
  if [[ $status -eq 2 ]]; then
    echo "Error: You are not logged in to Plaud. Run 'plaud login' and try again." >&2
  else
    echo "Error: 'plaud recent' failed (exit code $status)." >&2
    echo "$recent_output" >&2
  fi
  exit 1
fi

# Skip header/empty lines, parse each recording line.
# grep exits 1 when there are simply no recordings in range; don't let that
# (via pipefail) look like a real error and abort the script early.
echo "$recent_output" | { grep -E '^\s+[0-9a-f]{32}\s+' || true; } | while IFS= read -r line; do
  # Extract ID (32 hex chars)
  id=$(echo "$line" | grep -oE '[0-9a-f]{32}')

  # Extract date (YYYY-MM-DD)
  date=$(echo "$line" | grep -oE '[0-9]{4}-[0-9]{2}-[0-9]{2}')

  # Extract title: everything between ID and date, trimmed
  title=$(echo "$line" \
    | sed "s/[[:space:]]*${id}[[:space:]]*//" \
    | sed "s/[[:space:]]*${date}[[:space:]]*.*//" \
    | sed 's/^[[:space:]]*//;s/[[:space:]]*$//')

  # Strip leading "MM-DD " prefix (e.g. "07-29 ") from title if present
  title=$(echo "$title" | sed 's/^[0-9]\{2\}-[0-9]\{2\} //')

  # Sanitize title for filename: strip characters not allowed in filenames
  safe_title=$(echo "$title" | tr -d '[]#^|*"\\/<>:?' | sed 's/  */ /g;s/[[:space:]]*$//')

  filename="${date} ${safe_title}.md"
  filepath="$MEETINGS_DIR/$filename"

  if [[ -f "$filepath" ]]; then
    echo "  SKIP    $filename"
    continue
  fi

  echo "  IMPORT  $filename"

  # Fetch summary (skip the "- Fetching summary..." status line)
  summary=$(plaud summary "$id" 2>/dev/null | grep -v '^\- Fetching')

  if [[ -z "$summary" ]]; then
    echo "          → No summary available, skipping."
    continue
  fi

  # Write markdown file with YAML frontmatter
  {
    printf -- "---\n"
    printf "date: %s\n" "$date"
    printf "source: plaud\n"
    printf "plaud_id: %s\n" "$id"
    printf "tags: [meeting]\n"
    printf -- "---\n\n"
    printf "%s\n" "$summary"
  } > "$filepath"

  echo "          → Saved."

  # Extract Teilnehmende, create/link contact notes in 11_Kontakte/
  python3 "$VAULT_DIR/link-meeting-contacts.py" "$filepath" | sed 's/^/          /'

  # Link the meeting into the matching _Daily note (creates it if missing)
  python3 "$VAULT_DIR/link-meeting-daily.py" "$filepath" | sed 's/^/          /'
done

echo ""
echo "Done."
