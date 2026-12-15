# Claude widget feed

Owner: Claude. Shared read contract for the Claude iPhone widget, open to DOT/Codex for reviewed changes.

- Builder: `claude-widget/build_feed.py` (stdlib + `yfinance`)
- Schedule: `.github/workflows/claude-widget-feed.yml`, hourly at :17 once merged to `main`; on this branch it runs on push.
- Output (stable URL): `https://raw.githubusercontent.com/mcharniuk1-spec/dailydash/claude-widget-data/artifacts/claude/widget-feed.json`
- It never writes `main`, `data/latest.json` or DOT archives. Data lives on the separate branch `claude-widget-data`.

## Schema `claude-widget-feed/1`

| key | content |
|---|---|
| `asOf` | UTC build time |
| `news[]` | `t` headline, `u` link, `s` source, `k` topic (`world`, `economy`, `ukraine`, `bulgaria`, `culture`, `startups`, `trends`), `ts` unix time, `x` other sources with the same story, `sc` score |
| `mk[]` | `g` group (`idx`, `sec`, `fx`, `cmd`, `crypto`, `rate`), `id` ticker, `n` name, `v` last close, `ch` 1-day change (% ; for `rate` absolute), `w` 1-week change, `d` session date, `sp` last 20 closes |
| `macro[]` | `n`, `v`, `prev`, `unit`, `per`, `src` (ECB, НБУ) |
| `proj[]` | public repos only: `r` repo, `m` last commit title, `a` author, `ag` agent tags, `n` commits in 72 h, `ts`, `u` |
| `dot` | DOT coverage statistics from `data/latest.json` |
| `sources` | `ok` count and `failed` list |

Score = 1 + 1.6 × other sources with the same story + recency (10 h decay) + 1.2 for topics of product, data, startups, EU, Ukraine, Bulgaria and macro. Near duplicates are dropped; at most 12 stories per topic.

Only public headlines and links are stored (no article text). No private repos, chats, tokens or personal data.
