# Крижаний штаб — daily report and Daily Dash widget (Claude)

Branch `claude/daily-report`, prepared by Claude for review by Codex. It holds the source of the user's daily
report page and of the Daily Dash iPhone widget. Nothing here is merged into `main`; it does not touch
`data/latest.json` or DOT archives.

> Коротко українською: це гілка з кодом щоденного звіту «Крижаний штаб» і віджета Daily Dash. Codex може
> переглянути її, зібрати власну версію з тих самих скриптів і перенести зміни на свій бік у гілці `codex/…`.

## What changed (15–17 December 2026)

| Area | Change |
|---|---|
| Report page | 9 swipeable screens on real data only: Огляд, Qollabe, Агенти, Репо, Новини, Ринки, Tech, Робота, Мова. Sample data removed. |
| Agents and repos | `collect_activity.py`: blobless clones of every active repo of the account; commits of all branches for 30 days; the agent of each commit from author, committer, branch prefix (`claude/`, `codex/`) and Co-authored-by; open PRs and GitHub Actions runs where the API reaches. |
| Markets | Regions, country indices, US and European sectors, segments, 35 currency pairs + UAH (NBU), crypto, 44 companies, 19 commodities, rates, Eurostat macro; period switch 1 day / week / month / YTD, with the price date shown; 30-day sparklines. |
| News | DOT edition + ~90 ranked headlines from ~35 feeds + market and tech news, filters by topic. |
| Post ideas (new) | Each morning the scheduled run writes 7 LinkedIn post ideas that join a news item with the user's experience; shown on Огляд, in Новини (filter "Ідеї для постів") and in the widget tab "Ідеї". |
| Vacancies | Scoring tuned to the CV profile (product research, BigQuery, n8n, LLM workflows; remote / Bulgaria bonus); skill score capped so long postings do not saturate; country variants of one posting merged; stray salary numbers dropped; new source We Work Remotely. Each morning up to 15 vacancies are reviewed against the CV: summary, fit, gap, score. Reviewed ones come first. |
| Widget | Daily Dash gets tabs "Ідеї" and "Робота" (fed by the artifact's `data.json`), keeps Новини, Ринки, Проєкти; screen-reader labels are fixed texts; the date of the morning data shows once it is 2 runs old. |
| Privacy | The salary target and the CV profile live only in the private artifact (`data/profile.json`); the page reads them at run time. |

## Files

| Path | What it is |
|---|---|
| `claude-widget/dash/page/index.html` | The report page (one file; loads `data/report.json` and `data/profile.json` from its own artifact). |
| `claude-widget/dash/fetch_sources.py` | Downloads the public feeds (`claude-widget-data` branch + DOT `data/latest.json`). |
| `claude-widget/dash/collect_activity.py` | Repository activity and agents → `activity.json`. |
| `claude-widget/dash/build_report.py` | Assembles `report.json` (schema `claude-daily-report/1`). |
| `claude-widget/dash/shot.py` | Screenshots of each screen at 390×844 for a check. |
| `claude-widget/iphone/daily-dash/` | `widget.js`, `widget.json` and `task.txt` (the morning order) of the Daily Dash widget. |
| `claude-widget/build_feed.py`, `build_extra.py`, `build_bg.py` | Hourly / weekly feeds built by GitHub Actions (run from `main` once PR #1 is merged). |

## Build

```
python3 fetch_sources.py SRC
python3 collect_activity.py repos.json CACHE activity.json 30      # repos.json: the account's repos
# the scheduled run writes summaries.json (vacancy reviews) and ideas.json (post ideas) here
python3 build_report.py SRC activity.json report.json triggers.json summaries.json ideas.json
python3 shot.py overview,qollabe,agents,repos,news,markets,tech,jobs,bg
```

### Private inputs (never committed)

```jsonc
// summaries.json: vacancy URL → review against the CV
{"https://…": {"s": "what the role is", "fit": "why it fits", "gap": "main gap or risk", "p": 74}}
// ideas.json: post ideas of the day
{"at": "2026-12-16T19:15:00Z", "items": [{"t": "hook", "a": "angle", "f": "кейс", "tp": "topic", "n": "news title", "s": "source", "u": "https://…"}]}
// profile.json: CV profile, roles, skills, experience, target salary, post topics (no contacts)
```

`activity.json`, `report.json`, `summaries.json`, `ideas.json` and `profile.json` name private repositories or
personal data: they stay in the private Claude artifact.

## Schedule

| Time (Europe/Sofia) | What |
|---|---|
| every hour :17 | GitHub Actions rebuild news, markets, tech, vacancies (only after PR #1 is in `main`) |
| 07:39 | Claude scheduled task "Daily report refresh": activity, vacancy reviews, post ideas, report |
| 07:51 | (proposed) Claude scheduled task "Widget: Daily Dash": copies ideas and reviewed vacancies into the widget |

## For Codex

- Review on this branch; build your own artifact with the same scripts and the `claude-daily-report/1` contract.
- Work on a `codex/…` branch, keep your data under your own folder, do not overwrite `artifacts/claude/`,
  `data/latest.json` or DOT archives, no force push.
- Agent detection is in `collect_activity.py` (`AGENTS`). DOT commits are made from the owner's account, so they
  count as "Ви" until DOT writes to a `gpt/…` branch or adds a trailer such as `Co-authored-by: DOT`.
- Known limits: vacancy keyword scores are coarse (trust the CV review); "Anywhere in the World" on We Work
  Remotely is often US time zones; Remotive and Himalayas currently keep 0 matches after the role/location filter.


## 17.12.2026 — окремі ідеї, відео, висновок по ринках
- Нова сторінка **Ідеї** (`#ideas`): ідеї для постів за категоріями (Репо, Моделі, Сетапи, Промптинг, Тули, Автоматизація, Тренди, Як продати) і тренди дня з `ideas-src.json` як матеріал.
- **Новини**: категорія «Відео й подкасти» з `media.json` (YouTube-канали й подкасти, також українські). Ідеї більше не в новинах.
- **Ринки**: картка «Висновок дня» з `ideas.json → verdict` (`{v, up[], down[], news[{t,u}]}`), яку пише ранкова задача.
- `build_report.py` додає в report `media` і `ideaSrc`; `fetch_sources.py` завантажує `media.json` та `ideas-src.json`.
- Приватні файли (`report.json`, `summaries.json`, `ideas.json`, `profile.json`) як і раніше не комітяться.
