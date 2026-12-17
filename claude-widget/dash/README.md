# Крижаний штаб — daily report (Claude)

One mobile page with 9 swipeable screens, built only from real data, refreshed every morning before 08:00 (Europe/Sofia):

| Screen | What it shows | Source |
|---|---|---|
| Огляд | agents now, markets for the last trading day, top news, best vacancies, Qollabe, word of the day, data freshness | everything below |
| Qollabe | commits per day (30 d), who commits (Claude / Codex / you), latest commits, active branches, open PRs | `mcharniuk1-spec/qollabe` git history + GitHub API |
| Агенти | every agent (Claude, Codex, GPT/DOT, Actions, you): status, current task = last commit, counts 24 h / 7 d / 30 d, GitHub Actions runs, open PRs, all commits with filters | git history of all account repos |
| Репо | all repositories: commits 1 / 7 / 30 d, last push, agent split | same |
| Новини | DOT edition of the day + ~90 ranked headlines from ~35 RSS feeds + market and tech news, filter by category | `artifacts/claude/widget-feed.json`, `data/latest.json` |
| Ринки | regions, country indices, US and European sectors, thematic segments, 35 currency pairs + hryvnia (NBU), crypto, 44 companies, 19 commodities, rates, Eurostat macro, market news; period 1 day / week / month / YTD with the price date shown; 30-day sparklines | `artifacts/claude/markets.json` |
| Tech | new GitHub repos (stars, growth a day, how to use), products, funding rounds | `artifacts/claude/tech.json` |
| Робота | vacancies scored against the profile, short summary each, salary in EUR a month, skills, filters, growing companies, job boards | `artifacts/claude/work.json` |
| Мова | sentence of the hour with roles, words with forms, pronouns, article; 80 words of the day from the frequency dictionary; 24 grammar cards | page + `artifacts/claude/bg/` |

## Build

```
python3 fetch_sources.py SRC                       # public feeds (claude-widget-data + DOT latest.json)
python3 collect_activity.py repos.json CACHE activity.json 30   # repos.json = list of the account's repos
python3 build_report.py SRC activity.json report.json triggers.json summaries.json
# publish page/index.html as index.html and report.json as data/report.json of the artifact
python3 shot.py overview,qollabe,agents,repos,news,markets,tech,jobs,bg   # screenshots for a check
```

`activity.json` and `report.json` can name private repositories and commit titles: they live only in the private
Claude artifact and are never committed here. `summaries.json` maps a vacancy URL to a short Ukrainian summary
written by the agent that builds the report; new vacancies without one get an extract from the posting.

## For Codex

Use the same scripts and data contract (`schema: claude-daily-report/1`) to build your own artifact. Work on a
`codex/` branch, keep data under your own folder, and do not overwrite `artifacts/claude/`, `data/latest.json` or
DOT archives. Agent detection is in `collect_activity.py` (`AGENTS`): author, committer, branch prefix and
Co-authored-by trailers.
