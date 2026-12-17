#!/usr/bin/env python3
"""Collect real repository activity for the daily report.

Input: a JSON list of repos [{full_name, pushed_at, visibility}] (from Claude's list_repos).
For each repo pushed in the last WINDOW days it makes a blobless bare clone of all
branches (history since WINDOW days) and reads commits from every branch. Repos that
the GitHub API can reach (attached to the Claude session) also give open PRs and
recent workflow runs.

Output: activity.json. It can hold private repo names and commit titles, so it is
written only to the private artifact, never committed to a public repository.

Usage: python3 collect_activity.py repos.json cache_dir out.json [window_days]
"""
import json, os, re, subprocess, sys, time
from datetime import datetime, timedelta, timezone

AGENTS = [  # (name, regex on author/committer/email/branch/trailers)
    ("Claude", re.compile(r"claude|anthropic", re.I)),
    ("Codex", re.compile(r"codex", re.I)),
    ("GPT", re.compile(r"chatgpt|openai|\bgpt\b|\bdot\b", re.I)),
    ("Cursor", re.compile(r"cursor", re.I)),
    ("Actions", re.compile(r"github-actions|\[bot\]", re.I)),
]


def run(cmd, cwd=None, timeout=600):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)


def agent_of(*fields):
    text = " ".join(f or "" for f in fields)
    for name, rx in AGENTS:
        if rx.search(text):
            return name
    return "Ви"


def gh_json(path):
    r = run(["gh", "api", path], timeout=60)
    if r.returncode != 0:
        return None
    try:
        return json.loads(r.stdout)
    except ValueError:
        return None


def clone(full, cache, since):
    d = os.path.join(cache, full.replace("/", "__") + ".git")
    url = f"https://github.com/{full}"
    env = dict(os.environ, GIT_LFS_SKIP_SMUDGE="1")
    if os.path.isdir(d) and run(["git", "-C", d, "rev-parse", "--git-dir"]).returncode == 0:
        r = subprocess.run(["git", "-C", d, "fetch", "--prune", f"--shallow-since={since}", "origin",
                            "+refs/heads/*:refs/heads/*"], capture_output=True, text=True, timeout=900, env=env)
    else:
        base = ["git", "clone", "--bare", "--filter=blob:none", "--no-single-branch"]
        r = subprocess.run(base + [f"--shallow-since={since}", url, d], capture_output=True, text=True, timeout=900, env=env)
        if r.returncode != 0:  # shallow-since fails on repos whose branches end before the window
            subprocess.run(["rm", "-rf", d])
            r = subprocess.run(base + ["--depth=60", url, d], capture_output=True, text=True, timeout=900, env=env)
    ok = r.returncode == 0 and run(["git", "-C", d, "rev-parse", "--git-dir"]).returncode == 0
    return (d if ok else None), (r.stderr or "")[-300:]


def commits(d, since):
    fmt = "%x1e%H%x09%S%x1f%an%x1f%ae%x1f%cn%x1f%aI%x1f%s%x1f%(trailers:key=Co-authored-by,valueonly,separator=; )"
    r = run(["git", "-C", d, "log", "--all", "--source", f"--since={since}", f"--format={fmt}"])
    out = []
    for rec in r.stdout.split("\x1e"):
        rec = rec.strip("\n")
        if not rec:
            continue
        # --source prints the ref after the hash, separated by a tab
        p = rec.split("\x1f")
        if len(p) < 7:
            continue
        h, ref = (p[0].split("\t") + [""])[:2]
        out.append({"h": h[:7], "an": p[1], "ae": p[2], "cn": p[3], "t": p[4], "s": p[5][:140],
                    "co": p[6].strip(), "b": ref.replace("refs/heads/", "")})
    seen, uniq = set(), []
    for c in out:
        if c["h"] not in seen:
            seen.add(c["h"]); uniq.append(c)
    return uniq


def branches(d):
    r = run(["git", "-C", d, "for-each-ref", "--sort=-committerdate", "--format=%(refname:short)\x1f%(committerdate:iso-strict)", "refs/heads"])
    return [dict(zip(("b", "t"), line.split("\x1f"))) for line in r.stdout.splitlines() if "\x1f" in line]


def main():
    repos = json.load(open(sys.argv[1]))
    repos = repos.get("repos", repos) if isinstance(repos, dict) else repos
    cache, out_path = sys.argv[2], sys.argv[3]
    window = int(sys.argv[4]) if len(sys.argv) > 4 else 14
    os.makedirs(cache, exist_ok=True)
    now = datetime.now(timezone.utc)
    since = (now - timedelta(days=window)).strftime("%Y-%m-%d")
    res = {"asOf": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "window": window, "repos": [], "failed": {}}
    for r in repos:
        full = r["full_name"]
        pushed = r.get("pushed_at") or ""
        item = {"r": full, "vis": r.get("visibility", ""), "pushed": pushed, "fork": bool(r.get("fork")),
                "commits": [], "branches": [], "prs": None, "runs": None}
        active = pushed and datetime.fromisoformat(pushed.replace("Z", "+00:00")) > now - timedelta(days=window)
        if active:
            d, err = clone(full, cache, since)
            if d:
                cs = commits(d, since)
                for c in cs:
                    c["ag"] = agent_of(c["an"], c["ae"], c["cn"], c["b"], c["co"])
                item["commits"] = cs
                cut = (now - timedelta(days=window)).isoformat()
                item["branches"] = [b for b in branches(d) if b["t"] >= cut][:40]
            else:
                res["failed"][full] = err
            pr = gh_json(f"repos/{full}/pulls?state=open&per_page=30")
            if isinstance(pr, list):
                item["prs"] = [{"n": p["number"], "t": p["title"][:120], "b": p["head"]["ref"], "u": p["html_url"],
                                "c": p["created_at"], "ag": agent_of(p["head"]["ref"], p["user"]["login"], p["title"])} for p in pr]
            rn = gh_json(f"repos/{full}/actions/runs?per_page=30&created=>={since}")
            if isinstance(rn, dict):
                item["runs"] = [{"w": x["name"], "st": x["status"], "c": x["conclusion"], "t": x["created_at"],
                                 "b": x["head_branch"], "u": x["html_url"], "ev": x["event"]} for x in rn.get("workflow_runs", [])]
        res["repos"].append(item)
        time.sleep(0.2)
    json.dump(res, open(out_path, "w"), ensure_ascii=False)
    print(out_path, sum(len(x["commits"]) for x in res["repos"]), "commits;", len(res["failed"]), "failed")


if __name__ == "__main__":
    main()
