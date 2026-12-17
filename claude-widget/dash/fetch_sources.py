#!/usr/bin/env python3
"""Download the public feeds the daily report is built from.

Usage: python3 fetch_sources.py OUT_DIR
Reads mcharniuk1-spec/dailydash: branch claude-widget-data (artifacts/claude/...) and
DOT's edition on main (data/latest.json), through `gh api` (works in a Claude or Codex
session that has the repository attached, and in GitHub Actions).
"""
import json, os, subprocess, sys

REPO = "mcharniuk1-spec/dailydash"
OUT = sys.argv[1]


def raw(path, ref):
    r = subprocess.run(["gh", "api", f"repos/{REPO}/contents/{path}?ref={ref}", "-H", "Accept: application/vnd.github.raw"],
                       capture_output=True, timeout=120)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.decode()[:200])
    return r.stdout


def save(rel, data):
    p = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "wb") as f:
        f.write(data)


def main():
    base = "artifacts/claude/"
    for name in ("widget-feed.json", "markets.json", "tech.json", "work.json", "media.json", "ideas-src.json", "bg/index.json", "bg/grammar.json"):
        try:
            save(name, raw(base + name, "claude-widget-data"))
        except Exception as e:  # noqa: BLE001
            print("failed", name, e)
    try:
        idx = json.load(open(os.path.join(OUT, "bg/index.json")))
        for i in range(int(idx.get("pages", 0))):
            save(f"bg/deck/{i:03d}.json", raw(f"{base}bg/deck/{i:03d}.json", "claude-widget-data"))
    except Exception as e:  # noqa: BLE001
        print("failed bg deck", e)
    try:
        save("latest.json", raw("data/latest.json", "main"))
    except Exception as e:  # noqa: BLE001
        print("failed DOT latest", e)
    print("sources in", OUT)


if __name__ == "__main__":
    main()
