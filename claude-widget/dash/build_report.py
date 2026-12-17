#!/usr/bin/env python3
"""Assemble report.json for the daily report page (Крижаний штаб).

Usage: python3 build_report.py SRC_DIR ACTIVITY_JSON OUT_JSON [TRIGGERS_JSON] [SUMMARIES_JSON]

SRC_DIR holds the public feeds from the claude-widget-data branch (widget-feed.json,
markets.json, tech.json, work.json, bg/index.json, bg/grammar.json, bg/deck/NNN.json)
and DOT's edition as latest.json (dailydash main, data/latest.json).
ACTIVITY_JSON comes from collect_activity.py. It can name private repositories, so the
report goes only into the private artifact, never into a public repository.
Nothing here is sample data: a missing source becomes an empty section with its reason.
"""
import glob, html, json, os, re, sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone

SRC, ACT, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
TRIG = sys.argv[4] if len(sys.argv) > 4 else None
SUMS = sys.argv[5] if len(sys.argv) > 5 else None
IDEAS = sys.argv[6] if len(sys.argv) > 6 else None  # post ideas written by the daily run
NOW = datetime.now(timezone.utc)
MISSING = {}


def load(path, name=None):
    try:
        with open(path) as f:
            return json.load(f)
    except Exception as e:  # noqa: BLE001
        MISSING[name or os.path.basename(path)] = str(e)[:160]
        return None


def ts(s):
    try:
        return datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except ValueError:
        return None


# ------------------------------------------------------------------ activity
def activity():
    a = load(ACT, "activity") or {"repos": [], "window": 30}
    commits, prs, runs, repos = [], [], [], []
    for r in a["repos"]:
        name = r["r"].split("/", 1)[1]
        cs = r.get("commits") or []
        for c in cs:
            commits.append({"r": name, "o": r["r"], "h": c["h"], "t": c["t"], "s": c["s"], "b": c.get("b", ""), "ag": c.get("ag", "Ви")})
        for p in r.get("prs") or []:
            prs.append(dict(p, r=name))
        for x in r.get("runs") or []:
            runs.append(dict(x, r=name))
        last = max((c["t"] for c in cs), default=None)
        repos.append({"r": name, "o": r["r"], "vis": r.get("vis", ""), "pushed": r.get("pushed", ""), "fork": r.get("fork", False),
                      "n30": len(cs), "n7": sum(1 for c in cs if ts(c["t"]) and ts(c["t"]) > NOW - timedelta(days=7)),
                      "n1": sum(1 for c in cs if ts(c["t"]) and ts(c["t"]) > NOW - timedelta(days=1)),
                      "last": last, "lastS": next((c["s"] for c in cs if c["t"] == last), ""),
                      "branches": len(r.get("branches") or []), "prs": len(r.get("prs") or []),
                      "ag": dict(Counter(c.get("ag", "Ви") for c in cs)),
                      "runs": len(r.get("runs") or [])})
    commits.sort(key=lambda c: c["t"], reverse=True)
    repos.sort(key=lambda r: (r["last"] or r["pushed"] or ""), reverse=True)

    agents = []
    for ag in ["Claude", "Codex", "GPT", "Cursor", "Actions", "Ви"]:
        cs = [c for c in commits if c["ag"] == ag]
        ps = [p for p in prs if p.get("ag") == ag]
        if not cs and not ps:
            continue
        last = ts(cs[0]["t"]) if cs else None
        age_h = (NOW - last).total_seconds() / 3600 if last else None
        st = "running" if age_h is not None and age_h < 3 else "today" if age_h is not None and age_h < 24 else "idle"
        branches = sorted({(c["r"], c["b"]) for c in cs if c["b"] and ts(c["t"]) > NOW - timedelta(days=7)})
        agents.append({"ag": ag, "st": st, "last": cs[0]["t"] if cs else None, "task": cs[0]["s"] if cs else (ps[0]["t"] if ps else ""),
                       "where": f'{cs[0]["r"]} · {cs[0]["b"]}' if cs else "", "n1": sum(1 for c in cs if ts(c["t"]) > NOW - timedelta(days=1)),
                       "n7": sum(1 for c in cs if ts(c["t"]) > NOW - timedelta(days=7)), "n30": len(cs),
                       "repos": [k for k, _ in Counter(c["r"] for c in cs).most_common()], "sessions7": len(branches), "prs": len(ps)})
    for x in runs:  # workflows are agents of their own
        pass
    wf = defaultdict(list)
    for x in runs:
        wf[(x["r"], x["w"])].append(x)
    workflows = []
    for (rname, w), xs in wf.items():
        xs.sort(key=lambda x: x["t"], reverse=True)
        workflows.append({"r": rname, "w": w, "st": xs[0]["st"], "c": xs[0]["c"], "t": xs[0]["t"], "u": xs[0]["u"], "n": len(xs),
                          "ok": sum(1 for x in xs if x["c"] == "success"), "fail": sum(1 for x in xs if x["c"] == "failure")})
    workflows.sort(key=lambda x: x["t"], reverse=True)

    q = next((r for r in a["repos"] if r["r"].lower().endswith("/qollabe")), None)
    qollabe = None
    if q:
        days = [(NOW - timedelta(days=i)).strftime("%Y-%m-%d") for i in range(29, -1, -1)]
        per = Counter(str(ts(c["t"]).astimezone(timezone.utc).date()) for c in q.get("commits") or [] if ts(c["t"]))
        qollabe = {"o": q["r"], "days": days, "perDay": [per.get(d, 0) for d in days],
                   "commits": [c for c in commits if c["o"] == q["r"]][:60],
                   "branches": q.get("branches") or [], "prs": q.get("prs") or [],
                   "ag": dict(Counter(c.get("ag", "Ви") for c in q.get("commits") or [])), "home": "https://qollabe.vercel.app"}
    return {"asOf": a.get("asOf"), "window": a.get("window", 30), "agents": agents, "workflows": workflows, "prs": prs,
            "commits": commits[:220], "repos": repos, "qollabe": qollabe, "failed": a.get("failed", {})}


# ------------------------------------------------------------------ jobs
GOOD = re.compile(r"you will|you'll|responsib|own |build|analy|automat|integrat|pipeline|product|stakeholder|dashboard|data", re.I)


def plain(d):
    for _ in range(2):
        d = html.unescape(re.sub(r"<[^>]+>", " ", d or ""))
    return re.sub(r"\s+", " ", d).strip()


def summary(d):
    d = plain(d)
    sents = re.split(r"(?<=[.!?])\s+", d)
    pick = [s for s in sents if GOOD.search(s) and 30 < len(s) < 260][:2] or sents[:2]
    out = " ".join(pick)
    return (out[:230].rsplit(" ", 1)[0] + "…") if len(out) > 230 else out


def work():
    w = load(os.path.join(SRC, "work.json"), "work") or {}
    sums = load(SUMS, "summaries") if SUMS else None
    sums = sums or {}
    jobs = []
    skip = re.compile(r"\bintern(ship)?\b|working student|werkstudent|stagiaire|\bstage\b", re.I)
    for j in w.get("jobs", []):
        if skip.search(j.get("t", "")) or j.get("rel", 0) < 20:
            continue
        jj = dict(j)
        v = sums.get(j["u"])
        if isinstance(v, dict):  # a review against the CV: {s, fit, gap, p}
            jj["sum"] = v.get("s") or summary(j.get("d", ""))
            jj["fit"], jj["gap"], jj["cv"] = v.get("fit", ""), v.get("gap", ""), v.get("p")
        else:
            jj["sum"] = v or summary(j.get("d", ""))
        jj["own"] = bool(v)
        jj.pop("d", None)
        jobs.append(jj)
    jobs.sort(key=lambda j: (j.get("cv") is None, -(j["cv"] if j.get("cv") is not None else j.get("rel", 0))))  # reviewed against the CV first
    return {"asOf": w.get("asOf"), "jobs": jobs, "growing": w.get("growing", []), "boards": w.get("boards", []), "failed": w.get("failed")}


# ------------------------------------------------------------------ bulgarian
def bulgarian():
    idx = load(os.path.join(SRC, "bg", "index.json"), "bg/index") or {}
    gram = load(os.path.join(SRC, "bg", "grammar.json"), "bg/grammar") or []
    pages = sorted(glob.glob(os.path.join(SRC, "bg", "deck", "*.json")))
    words = []
    for p in pages:
        d = load(p) or {}
        words += d.get("words", [])
    words = [x for x in words if x.get("uk")]
    for x in words:
        x["uk"] = [u for u in x["uk"] if not u.startswith("-")][:3]
        x["en"] = (x.get("en") or [])[:1]
    n = len(words)
    day = (NOW.date() - datetime(2026, 1, 1).date()).days
    start = (day * 40) % n if n else 0
    today = (words[start:start + 80] + words[:max(0, start + 80 - n)]) if n else []
    return {"asOf": idx.get("asOf"), "total": idx.get("words"), "deck": n, "start": start, "words": today, "grammar": gram}


# ------------------------------------------------------------------ main
def main():
    feed = load(os.path.join(SRC, "widget-feed.json"), "widget-feed") or {}
    mk = load(os.path.join(SRC, "markets.json"), "markets") or {}
    tech = load(os.path.join(SRC, "tech.json"), "tech") or {}
    dot = load(os.path.join(SRC, "latest.json"), "DOT latest") or {}
    trig = load(TRIG, "scheduled tasks") if TRIG else None
    media = load(os.path.join(SRC, "media.json"), "media") or {}
    isrc = load(os.path.join(SRC, "ideas-src.json"), "idea sources") or {}
    rep = {
        "schema": "claude-daily-report/1", "asOf": NOW.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "news": {"asOf": feed.get("asOf"), "items": feed.get("news", []), "trends": feed.get("trends", []), "sources": feed.get("sources", {})},
        "dot": {k: dot.get(k) for k in ("editionDate", "publishedAt", "status", "dayContext", "editorial", "highlights", "coverage", "news")},
        "markets": {"asOf": mk.get("asOf"), "rows": mk.get("mk", []), "macro": mk.get("macro", []), "news": mk.get("news", []), "failed": mk.get("failed")},
        "tech": {"asOf": tech.get("asOf"), "repos": tech.get("repos", []), "products": tech.get("products", []), "funding": tech.get("funding", [])},
        "work": work(), "bg": bulgarian(), "act": activity(),
        "scheduled": trig, "ideas": (load(IDEAS, "ideas") if IDEAS else None) or {"items": []}, "missing": MISSING,
        # videos and podcasts to watch, and the trending material that post ideas are made from
        "media": {"asOf": media.get("asOf"), "items": media.get("items", [])},
        "ideaSrc": {"asOf": isrc.get("asOf"), "items": isrc.get("items", [])},
    }
    with open(OUT, "w") as f:
        json.dump(rep, f, ensure_ascii=False, separators=(",", ":"))
    print(OUT, os.path.getsize(OUT), "bytes; missing:", list(MISSING))


if __name__ == "__main__":
    main()
