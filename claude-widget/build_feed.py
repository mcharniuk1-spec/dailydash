#!/usr/bin/env python3
"""Claude widget feed for DailyDash.

Builds one compact JSON for the Claude iPhone widget: public news headlines (links only,
no article text), markets and sectors, a few macro figures, public trends and music charts,
public-repo agent activity and DOT coverage statistics.

Writes the file given as argv[1]. Every source is optional: a failure is recorded in
`sources.failed` and the rest still publishes. Only public data goes into this file.
"""
import datetime as dt
import html
import json
import math
import os
import re
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

UA = "Mozilla/5.0 (compatible; DailyDashClaudeFeed/1.0; +https://github.com/mcharniuk1-spec/dailydash)"
NOW = dt.datetime.now(dt.timezone.utc)
OWNER = "mcharniuk1-spec"
OUT = sys.argv[1] if len(sys.argv) > 1 else "widget-feed.json"
OK, FAILED = [], []


def get(url, timeout=25, headers=None):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*", **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def attempt(name, fn, default=None):
    try:
        out = fn()
        OK.append(name)
        return out
    except Exception as e:  # noqa: BLE001 - each source is optional
        FAILED.append(f"{name}: {type(e).__name__}: {str(e)[:120]}")
        return default


# ---------------------------------------------------------------- news (RSS / Atom / RDF)
FEEDS = [
    ("world", "BBC", "https://feeds.bbci.co.uk/news/world/rss.xml"),
    ("world", "The Guardian", "https://www.theguardian.com/world/rss"),
    ("world", "Al Jazeera", "https://www.aljazeera.com/xml/rss/all.xml"),
    ("world", "DW", "https://rss.dw.com/rdf/rss-en-world"),
    ("world", "Euronews", "https://www.euronews.com/rss?format=mrss&level=theme&name=news"),
    ("economy", "BBC Business", "https://feeds.bbci.co.uk/news/business/rss.xml"),
    ("economy", "Guardian Business", "https://www.theguardian.com/business/rss"),
    ("economy", "MarketWatch", "https://feeds.content.dowjones.io/public/rss/mw_topstories"),
    ("economy", "ECB", "https://www.ecb.europa.eu/rss/press.html"),
    ("economy", "Euronews Business", "https://www.euronews.com/rss?format=mrss&level=vertical&name=business"),
    ("ukraine", "Українська правда", "https://www.pravda.com.ua/rss/view_news/"),
    ("ukraine", "Kyiv Independent", "https://kyivindependent.com/news-archive/rss/"),
    ("ukraine", "Укрінформ", "https://www.ukrinform.ua/rss/block-lastnews"),
    ("ukraine", "Суспільне", "https://suspilne.media/rss/all.rss"),
    ("bulgaria", "Novinite", "https://www.novinite.com/services/news_rdf.php"),
    ("bulgaria", "Дневник", "https://www.dnevnik.bg/rss/"),
    ("bulgaria", "Mediapool", "https://www.mediapool.bg/rss/"),
    ("bulgaria", "Капитал", "https://www.capital.bg/rss/"),
    ("culture", "Guardian Culture", "https://www.theguardian.com/culture/rss"),
    ("culture", "Guardian Music", "https://www.theguardian.com/music/rss"),
    ("culture", "Pitchfork", "https://pitchfork.com/feed/feed-news/rss"),
    ("culture", "BBC Culture", "https://feeds.bbci.co.uk/news/entertainment_and_arts/rss.xml"),
    ("startups", "Silicon Canals", "https://siliconcanals.com/feed/"),
    # practical depth: product, data and AI practice; EU policy and economics
    ("startups", "Simon Willison", "https://simonwillison.net/atom/everything/"),
    ("startups", "Lenny's Newsletter", "https://www.lennysnewsletter.com/feed"),
    ("startups", "Mind the Product", "https://www.mindtheproduct.com/feed/"),
    ("startups", "The Pragmatic Engineer", "https://newsletter.pragmaticengineer.com/feed"),
    ("startups", "Crunchbase News", "https://news.crunchbase.com/feed/"),
    ("world", "Politico Europe", "https://www.politico.eu/feed/"),
    ("economy", "Bruegel", "https://www.bruegel.org/rss.xml"),
    ("economy", "Bloomberg Markets", "https://feeds.bloomberg.com/markets/news.rss"),
    ("ukraine", "Економічна правда (EN)", "https://www.epravda.com.ua/eng/rss/"),
    ("bulgaria", "BTA", "https://www.bta.bg/en/rss/free"),
    ("startups", "Sifted", "https://sifted.eu/feed"),
    ("startups", "TechCrunch", "https://techcrunch.com/feed/"),
    ("startups", "Product Hunt", "https://www.producthunt.com/feed"),
    ("startups", "Hacker News", "https://hnrss.org/frontpage?points=150"),
    ("startups", "The Verge", "https://www.theverge.com/rss/index.xml"),
]

# Words that make a story more useful to this reader (product, data, startups, EU, UA, BG, macro).
BOOST = re.compile(
    r"startup|стартап|funding|raises|raised|series [abc]|seed|accelerat|акселер|product|продукт|"
    r"\bai\b|\bші\b|штучн|data|дані|automation|автоматиз|knowledge|pipeline|saas|fintech|"
    r"\beu\b|\bєс\b|european|європ|bulgari|болгар|българ|varna|варна|ukrain|україн|"
    r"inflation|інфляц|инфлац|ecb|єцб|interest rate|ставк|gdp|ввп|бвп|euro|євро|евро|hiring|layoff",
    re.I,
)
STOP = set("about after again their there these those which while would could should other into from with that this have been were will than more most what when where your into over under also just".split())


def clean(s):
    s = html.unescape(re.sub(r"<[^>]+>", " ", s or ""))
    return re.sub(r"\s+", " ", s).strip()


def canon(u):
    try:
        p = urllib.parse.urlsplit(u.strip())
        q = [(k, v) for k, v in urllib.parse.parse_qsl(p.query) if not k.lower().startswith(("utm_", "at_", "ito", "cmp", "ns_"))]
        return urllib.parse.urlunsplit((p.scheme or "https", p.netloc, p.path, urllib.parse.urlencode(q), ""))
    except Exception:  # noqa: BLE001
        return u


def when(s):
    if not s:
        return None
    s = s.strip()
    try:
        d = parsedate_to_datetime(s)
    except Exception:  # noqa: BLE001
        try:
            d = dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
        except Exception:  # noqa: BLE001
            return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=dt.timezone.utc)
    return d


def local(tag):
    return tag.rsplit("}", 1)[-1].lower()


def parse_feed(raw, cat, src, cap=15):
    root = ET.fromstring(raw)
    out = []
    for el in root.iter():
        if local(el.tag) not in ("item", "entry"):
            continue
        title = link = date = None
        for ch in el:
            n = local(ch.tag)
            if n == "title" and not title:
                title = clean(ch.text)
            elif n == "link" and not link:
                link = (ch.get("href") if ch.get("href") and ch.get("rel", "alternate") == "alternate" else None) or (ch.text or "").strip() or None
            elif n in ("pubdate", "published", "updated", "date") and not date:
                date = when(ch.text)
        if not link:
            link = el.get("{http://www.w3.org/1999/02/22-rdf-syntax-ns#}about")
        if not title or not link or not link.startswith("https://"):
            continue
        if len(title) > 66:  # the widget shows every headline whole in 2 lines; longer ones do not fit a small widget
            continue
        if date and (NOW - date).total_seconds() > 48 * 3600:
            continue
        out.append({"t": title[:220], "u": canon(link), "s": src, "k": cat, "ts": int((date or NOW).timestamp())})
        if len(out) >= cap:
            break
    if not out:
        raise ValueError("no items")
    return out


def tokens(t):
    return {w for w in re.findall(r"\w{5,}", t.lower()) if w not in STOP}


def score_news(items):
    toks = [tokens(i["t"]) for i in items]
    for a, ia in enumerate(items):
        other = {ib["s"] for b, ib in enumerate(items) if b != a and ib["s"] != ia["s"] and len(toks[a] & toks[b]) >= 2}
        age_h = max(0.0, (NOW.timestamp() - ia["ts"]) / 3600)
        ia["x"] = len(other)
        ia["sc"] = round(1 + 1.6 * len(other) + 2.2 * math.exp(-age_h / 10) + (1.2 if BOOST.search(ia["t"]) else 0), 2)
    # drop near duplicates, keep the best scored one
    items.sort(key=lambda i: -i["sc"])
    kept, seen = [], []
    for i in items:
        tk = tokens(i["t"])
        if any(len(tk & s) >= max(3, 0.6 * min(len(tk), len(s))) for s in seen) or any(i["u"] == k["u"] for k in kept):
            continue
        kept.append(i)
        seen.append(tk)
    return kept


def news():
    items = []
    for cat, src, url in FEEDS:
        items += attempt("rss:" + src, lambda u=url, c=cat, s=src: parse_feed(get(u), c, s), [])
    items = score_news(items)
    per, out = {}, []
    for i in items:  # already best first
        if per.get(i["k"], 0) < 12:
            per[i["k"]] = per.get(i["k"], 0) + 1
            out.append(i)
    return out


# ---------------------------------------------------------------- trends and music
def google_trends(geo):
    raw = get(f"https://trends.google.com/trending/rss?geo={geo}")
    root = ET.fromstring(raw)
    out = []
    for el in root.iter("item"):
        title = clean(el.findtext("title"))
        traffic = ""
        news_url = None
        for ch in el.iter():
            n = local(ch.tag)
            if n == "approx_traffic" and not traffic:
                traffic = (ch.text or "").strip()
            if n == "news_item_url" and not news_url and (ch.text or "").startswith("https://"):
                news_url = ch.text.strip()
        if not title:
            continue
        u = news_url or "https://www.google.com/search?q=" + urllib.parse.quote(title)
        out.append({"t": title, "u": canon(u), "s": f"Тренди {geo} · {traffic}".strip(" ·"), "k": "trends", "ts": int(NOW.timestamp())})
        if len(out) >= 6:
            break
    if not out:
        raise ValueError("no trends")
    return out


def apple_music(cc):
    d = json.loads(get(f"https://rss.marketingtools.apple.com/api/v2/{cc}/music/most-played/10/songs.json"))
    res = d["feed"]["results"]
    return [{"t": f"{r['name']} — {r['artistName']}", "u": r["url"], "s": f"Apple Music {cc.upper()} #{n + 1}", "k": "trends", "ts": int(NOW.timestamp())}
            for n, r in enumerate(res[:4]) if str(r.get("url", "")).startswith("https://")]


def trends():
    out = []
    for geo in ("UA", "BG", "US"):
        out += attempt("trends:" + geo, lambda g=geo: google_trends(g), [])
    for cc in ("ua", "bg", "us"):
        out += attempt("music:" + cc, lambda c=cc: apple_music(c), [])
    kept, seen = [], []
    for i in out:  # the same trend in 2 spellings or 2 countries: keep the first
        tk = {w[:5] for w in re.findall(r"\w{4,}", i["t"].lower())}
        if tk and any(len(tk & s) >= max(1, min(len(tk), len(s)) // 2) for s in seen):
            continue
        seen.append(tk)
        kept.append(i)
    for n, i in enumerate(kept):
        i["sc"] = round(5 - n * 0.05, 2)
        i["x"] = 0
    return kept[:20]


# ---------------------------------------------------------------- markets (Yahoo Finance via yfinance)
TICKERS = [
    ("idx", "^GSPC", "S&P 500"), ("idx", "^IXIC", "Nasdaq"), ("idx", "^STOXX50E", "Euro Stoxx 50"),
    ("idx", "^GDAXI", "DAX"), ("idx", "^FTSE", "FTSE 100"), ("idx", "^N225", "Nikkei 225"),
    ("sec", "XLK", "Технології"), ("sec", "XLC", "Комунікації"), ("sec", "XLY", "Спож. циклічні"),
    ("sec", "XLP", "Спож. базові"), ("sec", "XLV", "Медицина"), ("sec", "XLF", "Фінанси"),
    ("sec", "XLI", "Промисловість"), ("sec", "XLE", "Енергетика"), ("sec", "XLB", "Матеріали"),
    ("sec", "XLU", "Комунальні"), ("sec", "XLRE", "Нерухомість"),
    ("fx", "EURUSD=X", "EUR/USD"),
    ("fx", "EURGBP=X", "EUR/GBP"), ("fx", "EURPLN=X", "EUR/PLN"), ("fx", "EURCHF=X", "EUR/CHF"), ("fx", "USDJPY=X", "USD/JPY"),
    ("cmd", "GC=F", "Золото"), ("cmd", "BZ=F", "Нафта Brent"), ("cmd", "TTF=F", "Газ TTF"),
    ("crypto", "BTC-USD", "Bitcoin"), ("crypto", "ETH-USD", "Ethereum"),
    ("rate", "^TNX", "UST 10Y, %"), ("rate", "^VIX", "VIX"),
]


def sig(v):
    if v == 0 or v is None or not math.isfinite(v):
        return v
    return round(v, max(0, 4 - int(math.floor(math.log10(abs(v)))) - 1))


def markets():
    import yfinance as yf  # noqa: PLC0415

    syms = [t for _, t, _ in TICKERS]
    data = yf.download(syms, period="1mo", interval="1d", group_by="ticker", progress=False, auto_adjust=False, threads=True)
    out = []
    for g, t, n in TICKERS:
        try:
            s = data[t]["Close"].dropna()
            if len(s) < 2:
                raise ValueError("short")
            last, prev = float(s.iloc[-1]), float(s.iloc[-2])
            wk = float(s.iloc[-6]) if len(s) >= 6 else None
            row = {"g": g, "id": t, "n": n, "v": sig(last), "d": s.index[-1].strftime("%Y-%m-%d"), "sp": [sig(float(x)) for x in s.iloc[-20:]]}
            if g == "rate":
                row["ch"] = round(last - prev, 3)
                row["w"] = round(last - wk, 3) if wk else None
                row["unit"] = "pp" if t == "^TNX" else "pt"
            else:
                row["ch"] = round((last / prev - 1) * 100, 2)
                row["w"] = round((last / wk - 1) * 100, 2) if wk else None
            out.append(row)
        except Exception as e:  # noqa: BLE001
            FAILED.append(f"market:{t}: {type(e).__name__}")
    at = next((i for i, r in enumerate(out) if r["id"] == "EURUSD=X"), len(out) - 1) + 1
    for code in ("USD", "EUR"):
        row = attempt("nbu:" + code, lambda c=code: nbu(c))
        if row:
            out.insert(at, row)
            at += 1
    if not out:
        raise ValueError("no market rows")
    return out


# ---------------------------------------------------------------- macro (ECB data API, NBU)
def ecb(series, name, unit):
    d = json.loads(get(f"https://data-api.ecb.europa.eu/service/data/{series}?lastNObservations=2&format=jsondata", headers={"Accept": "application/json"}))
    ser = next(iter(d["dataSets"][0]["series"].values()))["observations"]
    periods = d["structure"]["dimensions"]["observation"][0]["values"]
    keys = sorted(ser, key=int)
    last = ser[keys[-1]][0]
    prev = ser[keys[-2]][0] if len(keys) > 1 else None
    return {"n": name, "v": round(float(last), 2), "prev": round(float(prev), 2) if prev is not None else None, "unit": unit,
            "per": periods[int(keys[-1])]["id"], "src": "ECB"}


def nbu_rate(code, day=None):
    q = f"&date={day.strftime('%Y%m%d')}" if day else ""
    d = json.loads(get(f"https://bank.gov.ua/NBUStatService/v1/statdirectory/exchange?valcode={code}{q}&json"))[0]
    return float(d["rate"]), d.get("exchangedate", "")


def nbu(code):
    """Official NBU rate as a market row, with the change against the previous different official date."""
    last, per = nbu_rate(code)
    when_ = dt.datetime.strptime(per, "%d.%m.%Y")
    prev = None
    for back in range(1, 7):
        v, p = nbu_rate(code, when_ - dt.timedelta(days=back))
        if p != per:
            prev = v
            break
    return {"g": "fx", "id": "NBU:" + code, "n": f"{code}/UAH (НБУ)", "v": round(last, 4), "d": when_.strftime("%Y-%m-%d"),
            "ch": round((last / prev - 1) * 100, 2) if prev else None, "w": None, "sp": []}


def fresh(m, days=120):
    try:
        p = m["per"] if len(m["per"]) > 7 else m["per"] + "-28"
        return (NOW - dt.datetime.fromisoformat(p).replace(tzinfo=dt.timezone.utc)).days <= days or m["n"].startswith("Ставка")
    except Exception:  # noqa: BLE001
        return False


def macro():
    out = [
        attempt("ecb:dfr", lambda: ecb("FM/B.U2.EUR.4F.KR.DFR.LEV", "Ставка ЄЦБ", "%")),
        attempt("ecb:hicp", lambda: ecb("ICP/M.U2.N.000000.4.ANR", "Інфляція ЄЗ", "%")),
    ]
    return [m for m in out if m and fresh(m)]


# ---------------------------------------------------------------- public project activity (GitHub)
AGENT = re.compile(r"claude|codex|gpt|openai|dot|bot|actions|agent", re.I)


def gh(path):
    tok = os.environ.get("GITHUB_TOKEN")
    h = {"Accept": "application/vnd.github+json"}
    if tok:
        h["Authorization"] = "Bearer " + tok
    return json.loads(get("https://api.github.com" + path, headers=h))


def projects():
    """Push activity of the last 72 h in the owner's public repos, all branches and all actors (agents and bots too)."""
    cutoff = NOW - dt.timedelta(hours=72)
    by = {}
    repos = [r for r in gh(f"/users/{OWNER}/repos?sort=pushed&per_page=15&type=owner") if not r.get("private") and (when(r.get("pushed_at")) or cutoff) >= cutoff]
    for r in repos[:10]:
        try:
            evs = gh(f"/repos/{OWNER}/{r['name']}/events?per_page=100")
        except Exception:  # noqa: BLE001
            continue
        for e in evs:
            if e.get("type") != "PushEvent":
                continue
            t = when(e.get("created_at"))
            if not t or t < cutoff:
                continue
            repo = e["repo"]["name"].split("/", 1)[-1]
            pl = e.get("payload") or {}
            commits = pl.get("commits") or []
            branch = (pl.get("ref") or "").replace("refs/heads/", "")
            if branch == "claude-widget-data":
                continue  # the feed's own data commits are not project work
            p = by.setdefault(repo, {"r": repo, "m": "", "a": "", "ag": set(), "n": 0, "ts": 0, "u": f"https://github.com/{OWNER}/{repo}", "b": ""})
            p["n"] += len(commits) or int(pl.get("size") or 1)
            for c in commits:
                m = AGENT.search(((c.get("author") or {}).get("name") or "") + " " + (c.get("message") or "")[:200])
                if m:
                    p["ag"].add(m.group(0).lower())
            if t.timestamp() > p["ts"]:
                # the newest commit title that is short enough to show whole (the widget never cuts text)
                titles = [((c.get("message") or "").splitlines() or [""])[0].strip() for c in reversed(commits)]
                short = next((x for x in titles if 0 < len(x) <= 80), "")
                last = commits[-1] if commits else {}
                p.update(ts=int(t.timestamp()), b=branch, a=(last.get("author") or {}).get("name") or (e.get("actor") or {}).get("login") or "",
                         m=short or f"push у {branch}"[:80],
                         u=f"https://github.com/{OWNER}/{repo}/commit/{last['sha']}" if last.get("sha") else f"https://github.com/{OWNER}/{repo}/tree/{branch}")
    out = [{**p, "ag": sorted(p["ag"])[:3]} for p in by.values()]
    out.sort(key=lambda p: -p["ts"])
    return out[:12]


def dot_stats():
    d = json.loads(get(f"https://raw.githubusercontent.com/{OWNER}/dailydash/main/data/latest.json"))
    cov = d.get("coverage") or {}
    cats = {k: {"c": int(v.get("current") or 0), "a": int(v.get("all") or 0)} for k, v in (cov.get("categories") or {}).items()}
    return {"date": d.get("editionDate"), "status": d.get("status"), "published": d.get("publishedAt"),
            "current": cov.get("current"), "context": cov.get("context"), "cats": cats}


def main():
    feed = {
        "schema": "claude-widget-feed/1",
        "asOf": NOW.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "note": "Public headlines with links only; markets via Yahoo Finance (yfinance), macro via ECB and NBU, trends via Google Trends and Apple Music RSS, activity from public GitHub repos.",
        "news": news() + trends(),
        "mk": attempt("markets", markets, []),
        "macro": macro(),
        "proj": attempt("github", projects, []),
        "dot": attempt("dot", dot_stats, None),
    }
    feed["sources"] = {"ok": len(OK), "failed": FAILED[:40]}
    text = json.dumps(feed, ensure_ascii=False, separators=(",", ":"))
    if len(text.encode()) > 400_000:
        raise SystemExit("feed too large")
    if len(feed["news"]) < 5:
        raise SystemExit("too few news items; keeping the previous feed")
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"news={len(feed['news'])} markets={len(feed['mk'])} macro={len(feed['macro'])} proj={len(feed['proj'])} bytes={len(text.encode())}")
    print("failed:", *FAILED, sep="\n  ")


if __name__ == "__main__":
    main()
