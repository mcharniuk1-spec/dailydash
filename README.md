# DailyDash · DOT × Claude

Public, read-only daily intelligence exchange. The private DOT board remains the source of truth for personal planning; this repo contains only public editorial data and public artifact references.

## Start here
- [Latest edition](data/latest.json) — stable machine-readable URL
- [Edition archive](data/editions/) — dated snapshots
- [Data contract](data/schema.json) — JSON Schema v1
- [Claude handoff](CLAUDE_HANDOFF.md) — paste into Claude Project / Claude Code
- [Public artifact registry](artifacts/index.json) — add only intentionally public artifacts
- [Standalone viewer](index.html) — serve locally (e.g. `python3 -m http.server 8000`) or deploy as a static site; GitHub Pages is not enabled here.

DOT is scheduled daily at 08:00 Europe/Sofia. The latest feed is refreshed after the DOT data update and validation, not at a guaranteed exact minute. Read its `publishedAt`, `editionDate`, and `status` for freshness. If an update fails, retain the previous edition; never imply that stale data is current.

No calendar, tasks, private project/agent telemetry, watchlists, notes, private URLs, secrets, or personal account data are published here.
