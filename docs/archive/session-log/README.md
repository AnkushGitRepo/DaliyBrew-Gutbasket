# Session log archive

[`docs/session-log.md`](../../session-log.md) keeps only the newest entries, so an agent can read it whole at the start of a session. Every
older entry is here, **as it was written**, one file per month (`YYYY-MM.md`, oldest entry first). Nothing is deleted, summarised or reworded.
The only edit is that relative links gain two levels, because this folder is two levels deeper than `docs/`.

## Finding an entry

Do not read these files whole. Search them, then read only the lines you need:

```bash
# every entry title, with its file and line number
grep -n '^## ' docs/archive/session-log/*.md

# entries that mention a topic (case-insensitive)
grep -rn -i 'some topic' docs/archive/session-log/ | cut -c1-200

# read one entry: take its line number from the list above
sed -n '120,140p' docs/archive/session-log/2026-11.md
```

With the Read tool, pass `offset` and `limit` instead of reading the whole file.

## Rolling the live log

When `docs/session-log.md` has more than 15 entries:

1. Cut the oldest entries until 12 remain.
2. Append them to the end of `docs/archive/session-log/YYYY-MM.md` for the month in each heading's date, oldest first, unchanged.
   A new month gets a file with a one-line header (`# Session log archive — YYYY-MM`).
3. If a moved entry has a relative link such as `./decisions/0021-x.md`, make it `../../decisions/0021-x.md`.
4. Commit the move on its own (`docs: roll the session log into the archive`).
