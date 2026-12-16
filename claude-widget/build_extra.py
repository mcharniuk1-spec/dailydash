#!/usr/bin/env python3
"""Extra feeds for the Claude widgets: markets.json, tech.json and work.json.

markets.json  indices of the US, the EU (aggregate and by country), top economies, US and European sectors,
              growth segments (thematic ETFs), FX (with NBU hryvnia), crypto, big companies, commodities,
              rates, Eurostat macro (EU, euro area, Bulgaria and the largest EU economies) and market news.
tech.json     new GitHub repositories with a category, an icon and a line on how to use them; products
              (Product Hunt, Show HN) and funding news.
work.json     public EU and remote vacancies for product, data, business-analyst and automation roles,
              scored against a skills profile, with salary in EUR a month where the posting gives one,
              plus a curated list of startup job boards.

All of it is public. Every source is optional: a failure goes to `failed` and the rest still publishes.
"""
import datetime as dt
import json
import math
import os
import re
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_feed as B  # noqa: E402

NOW = B.NOW
OUTDIR = sys.argv[1] if len(sys.argv) > 1 else "."
FAILED = B.FAILED

# ---------------------------------------------------------------- markets
# (group, ticker, name, region). region: US, EU, EU country code, UA, BG, WORLD
M = [
    # United States
    ("idx", "^GSPC", "S&P 500", "US"), ("idx", "^IXIC", "Nasdaq", "US"), ("idx", "^DJI", "Dow Jones", "US"), ("idx", "^RUT", "Russell 2000", "US"),
    # EU aggregates and countries
    ("idx", "^STOXX", "Stoxx 600", "EU"), ("idx", "^STOXX50E", "Euro Stoxx 50", "EU"),
    ("idx", "^GDAXI", "DAX", "DE"), ("idx", "^FCHI", "CAC 40", "FR"), ("idx", "FTSEMIB.MI", "FTSE MIB", "IT"), ("idx", "^IBEX", "IBEX 35", "ES"),
    ("idx", "^AEX", "AEX", "NL"), ("idx", "^BFX", "BEL 20", "BE"), ("idx", "^ATX", "ATX", "AT"), ("idx", "PSI20.LS", "PSI", "PT"),
    ("idx", "^ISEQ", "ISEQ", "IE"), ("idx", "^OMXH25", "OMX Helsinki 25", "FI"), ("idx", "^OMX", "OMX Stockholm 30", "SE"),
    ("idx", "^OMXC25", "OMX Copenhagen 25", "DK"), ("idx", "EPOL", "Польща (EPOL ETF)", "PL"),
    ("idx", "GD.AT", "Athens General", "GR"),
    # Top economies outside the EU
    ("idx", "000001.SS", "Shanghai Composite", "CN"), ("idx", "^N225", "Nikkei 225", "JP"), ("idx", "^BSESN", "Sensex", "IN"),
    ("idx", "^FTSE", "FTSE 100", "GB"), ("idx", "^GSPTSE", "S&P/TSX", "CA"), ("idx", "^BVSP", "Bovespa", "BR"), ("idx", "^KS11", "KOSPI", "KR"),
    ("idx", "^AXJO", "ASX 200", "AU"), ("idx", "^HSI", "Hang Seng", "HK"), ("idx", "^SSMI", "SMI", "CH"), ("idx", "XU100.IS", "BIST 100", "TR"),
    # US sectors (S&P 500 Select Sector SPDRs)
    ("sec", "XLK", "Технології", "US"), ("sec", "XLC", "Комунікації", "US"), ("sec", "XLY", "Спож. циклічні", "US"), ("sec", "XLP", "Спож. базові", "US"),
    ("sec", "XLV", "Медицина", "US"), ("sec", "XLF", "Фінанси", "US"), ("sec", "XLI", "Промисловість", "US"), ("sec", "XLE", "Енергетика", "US"),
    ("sec", "XLB", "Матеріали", "US"), ("sec", "XLU", "Комунальні", "US"), ("sec", "XLRE", "Нерухомість", "US"),
    # European sectors (iShares STOXX Europe 600 sector ETFs, Xetra)
    ("sec", "EXV1.DE", "Банки", "EU"), ("sec", "EXV3.DE", "Технології", "EU"), ("sec", "EXV4.DE", "Медицина", "EU"), ("sec", "EXH1.DE", "Нафта й газ", "EU"),
    ("sec", "EXV6.DE", "Сировина", "EU"), ("sec", "EXH4.DE", "Промисловість", "EU"), ("sec", "EXV5.DE", "Автопром", "EU"), ("sec", "EXH3.DE", "Їжа й напої", "EU"),
    ("sec", "EXH9.DE", "Комунальні", "EU"), ("sec", "EXV2.DE", "Телеком", "EU"), ("sec", "EXH5.DE", "Страхування", "EU"),
    # Growth segments (thematic ETFs)
    ("theme", "SMH", "Напівпровідники", "WORLD"), ("theme", "IGV", "Софт", "WORLD"), ("theme", "AIQ", "ШІ", "WORLD"), ("theme", "BOTZ", "Роботи", "WORLD"),
    ("theme", "CIBR", "Кібербезпека", "WORLD"), ("theme", "SKYY", "Хмари", "WORLD"), ("theme", "ICLN", "Чиста енергія", "WORLD"), ("theme", "URA", "Уран", "WORLD"),
    ("theme", "LIT", "Літій і батареї", "WORLD"), ("theme", "ITA", "Оборона", "WORLD"), ("theme", "XBI", "Біотех", "WORLD"), ("theme", "ARKK", "Інновації ARK", "WORLD"),
    ("theme", "GDX", "Золотодобувні", "WORLD"), ("theme", "ESPO", "Ігри й кіберспорт", "WORLD"),
    # FX
    ("fx", "EURUSD=X", "EUR/USD", "EU"), ("fx", "DX-Y.NYB", "Індекс долара", "US"), ("fx", "EURGBP=X", "EUR/GBP", "EU"), ("fx", "EURCHF=X", "EUR/CHF", "EU"),
    ("fx", "EURPLN=X", "EUR/PLN", "PL"), ("fx", "EURCZK=X", "EUR/CZK", "CZ"), ("fx", "EURHUF=X", "EUR/HUF", "HU"), ("fx", "EURRON=X", "EUR/RON", "RO"),
    ("fx", "EURSEK=X", "EUR/SEK", "SE"), ("fx", "USDJPY=X", "USD/JPY", "JP"), ("fx", "USDCNY=X", "USD/CNY", "CN"), ("fx", "USDTRY=X", "USD/TRY", "TR"),
    ("fx", "GBPUSD=X", "GBP/USD", "GB"), ("fx", "USDCHF=X", "USD/CHF", "CH"), ("fx", "EURJPY=X", "EUR/JPY", "JP"), ("fx", "EURNOK=X", "EUR/NOK", "NO"),
    ("fx", "EURDKK=X", "EUR/DKK", "DK"), ("fx", "EURCNY=X", "EUR/CNY", "CN"), ("fx", "EURTRY=X", "EUR/TRY", "TR"), ("fx", "USDCAD=X", "USD/CAD", "CA"),
    ("fx", "AUDUSD=X", "AUD/USD", "AU"), ("fx", "NZDUSD=X", "NZD/USD", "NZ"), ("fx", "USDINR=X", "USD/INR", "IN"), ("fx", "USDBRL=X", "USD/BRL", "BR"),
    ("fx", "USDMXN=X", "USD/MXN", "MX"), ("fx", "USDZAR=X", "USD/ZAR", "ZA"), ("fx", "USDKRW=X", "USD/KRW", "KR"), ("fx", "USDSGD=X", "USD/SGD", "SG"),
    ("fx", "USDHKD=X", "USD/HKD", "HK"), ("fx", "EURRSD=X", "EUR/RSD", "RS"), ("fx", "USDILS=X", "USD/ILS", "IL"), ("fx", "USDKZT=X", "USD/KZT", "KZ"),
    # Crypto
    ("crypto", "BTC-USD", "Bitcoin", "WORLD"), ("crypto", "ETH-USD", "Ethereum", "WORLD"), ("crypto", "SOL-USD", "Solana", "WORLD"), ("crypto", "XRP-USD", "XRP", "WORLD"),
    ("crypto", "BNB-USD", "BNB", "WORLD"), ("crypto", "DOGE-USD", "Dogecoin", "WORLD"), ("crypto", "ADA-USD", "Cardano", "WORLD"),
    # Companies
    ("co", "NVDA", "Nvidia", "US"), ("co", "AAPL", "Apple", "US"), ("co", "MSFT", "Microsoft", "US"), ("co", "GOOGL", "Alphabet", "US"), ("co", "AMZN", "Amazon", "US"),
    ("co", "META", "Meta", "US"), ("co", "TSLA", "Tesla", "US"), ("co", "AVGO", "Broadcom", "US"), ("co", "TSM", "TSMC", "WORLD"), ("co", "JPM", "JPMorgan", "US"),
    ("co", "PLTR", "Palantir", "US"), ("co", "ASML", "ASML", "NL"), ("co", "SAP.DE", "SAP", "DE"), ("co", "NOVO-B.CO", "Novo Nordisk", "DK"), ("co", "MC.PA", "LVMH", "FR"),
    ("co", "SIE.DE", "Siemens", "DE"), ("co", "RHM.DE", "Rheinmetall", "DE"), ("co", "SPOT", "Spotify", "SE"),
    ("co", "LLY", "Eli Lilly", "US"), ("co", "BRK-B", "Berkshire", "US"), ("co", "V", "Visa", "US"), ("co", "WMT", "Walmart", "US"), ("co", "XOM", "ExxonMobil", "US"),
    ("co", "NFLX", "Netflix", "US"), ("co", "ORCL", "Oracle", "US"), ("co", "AMD", "AMD", "US"), ("co", "CRM", "Salesforce", "US"),
    ("co", "AZN.L", "AstraZeneca", "GB"), ("co", "SHEL.L", "Shell", "GB"), ("co", "HSBA.L", "HSBC", "GB"), ("co", "NESN.SW", "Nestlé", "CH"), ("co", "ROG.SW", "Roche", "CH"),
    ("co", "TTE.PA", "TotalEnergies", "FR"), ("co", "AIR.PA", "Airbus", "FR"), ("co", "OR.PA", "L'Oréal", "FR"), ("co", "SU.PA", "Schneider Electric", "FR"),
    ("co", "ALV.DE", "Allianz", "DE"), ("co", "ITX.MC", "Inditex", "ES"), ("co", "UCG.MI", "UniCredit", "IT"), ("co", "RACE.MI", "Ferrari", "IT"),
    ("co", "ADYEN.AS", "Adyen", "NL"), ("co", "7203.T", "Toyota", "JP"), ("co", "005930.KS", "Samsung", "KR"), ("co", "0700.HK", "Tencent", "CN"), ("co", "BABA", "Alibaba", "CN"),
    # Commodities
    ("cmd", "GC=F", "Золото", "WORLD"), ("cmd", "SI=F", "Срібло", "WORLD"), ("cmd", "BZ=F", "Нафта Brent", "WORLD"), ("cmd", "NG=F", "Газ Henry Hub", "US"),
    ("cmd", "TTF=F", "Газ TTF", "EU"), ("cmd", "HG=F", "Мідь", "WORLD"), ("cmd", "ZW=F", "Пшениця", "WORLD"), ("cmd", "ZC=F", "Кукурудза", "WORLD"), ("cmd", "ZS=F", "Соя", "WORLD"),
    ("cmd", "CL=F", "Нафта WTI", "US"), ("cmd", "PL=F", "Платина", "WORLD"), ("cmd", "PA=F", "Паладій", "WORLD"), ("cmd", "ALI=F", "Алюміній", "WORLD"),
    ("cmd", "KC=F", "Кава", "WORLD"), ("cmd", "CC=F", "Какао", "WORLD"), ("cmd", "SB=F", "Цукор", "WORLD"), ("cmd", "CT=F", "Бавовна", "WORLD"),
    ("cmd", "LE=F", "Велика рогата худоба", "US"), ("cmd", "RB=F", "Бензин RBOB", "US"),
    # Regions (broad ETFs)
    ("reg", "URTH", "Світ (MSCI World)", "WORLD"), ("reg", "VT", "Увесь світ", "WORLD"), ("reg", "EEM", "Ринки, що розвиваються", "WORLD"),
    ("reg", "VGK", "Європа", "EU"), ("reg", "SPY", "США", "US"), ("reg", "AAXJ", "Азія без Японії", "ASIA"), ("reg", "EWJ", "Японія", "JP"),
    ("reg", "ILF", "Латинська Америка", "LATAM"), ("reg", "AFK", "Африка", "AFRICA"), ("reg", "GULF", "Близький Схід", "ME"), ("reg", "FM", "Фронтир-ринки", "WORLD"),
    ("reg", "EWU", "Велика Британія", "GB"), ("reg", "EWG", "Німеччина", "DE"), ("reg", "EWQ", "Франція", "FR"), ("reg", "EWI", "Італія", "IT"), ("reg", "EWP", "Іспанія", "ES"),
    # Rates and risk
    ("rate", "^TNX", "UST 10Y, %", "US"), ("rate", "^IRX", "UST 3M, %", "US"), ("rate", "^VIX", "VIX", "US"),
]


def pctch(a, b):
    return round((a / b - 1) * 100, 2) if a is not None and b not in (None, 0) else None


def markets():
    import yfinance as yf  # noqa: PLC0415

    data = yf.download([t for _, t, _, _ in M], period="1y", interval="1d", group_by="ticker", progress=False, auto_adjust=False, threads=True)
    year = NOW.year
    out = []
    for g, t, n, reg in M:
        try:
            s = data[t]["Close"].dropna()
            if len(s) < 2:
                raise ValueError("short")
            last = float(s.iloc[-1])
            at = lambda k: float(s.iloc[-k]) if len(s) >= k else None  # noqa: E731
            ytd_base = s[s.index.year < year]
            ytd0 = float(ytd_base.iloc[-1]) if len(ytd_base) else float(s.iloc[0])
            row = {"g": g, "id": t, "n": n, "r": reg, "v": B.sig(last), "d": s.index[-1].strftime("%Y-%m-%d"), "sp": [B.sig(float(x)) for x in s.iloc[-30:]]}
            if g == "rate":
                row.update(unit="pp" if t != "^VIX" else "pt", ch=round(last - at(2), 3), w=round(last - at(6), 3) if at(6) else None,
                           m=round(last - at(22), 3) if at(22) else None, ytd=round(last - ytd0, 3))
            else:
                row.update(ch=pctch(last, at(2)), w=pctch(last, at(6)), m=pctch(last, at(22)), ytd=pctch(last, ytd0))
            out.append(row)
        except Exception as e:  # noqa: BLE001
            FAILED.append(f"market:{t}: {type(e).__name__}")
    for code in ("USD", "EUR", "PLN"):
        row = B.attempt("nbu:" + code, lambda c=code: B.nbu(c))
        if row:
            row.update(r="UA", n=f"{code}/UAH (НБУ)")
            out.append(row)
    return out


# Eurostat: latest value per geography for a few headline indicators (no key needed)
EUROSTAT = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"
GEOS = ["EU27_2020", "EA20", "BG", "DE", "FR", "IT", "ES", "NL", "PL", "RO"]
GEONAME = {"EU27_2020": "ЄС-27", "EA20": "Єврозона", "BG": "Болгарія", "DE": "Німеччина", "FR": "Франція", "IT": "Італія", "ES": "Іспанія", "NL": "Нідерланди", "PL": "Польща", "RO": "Румунія"}
INDICATORS = [
    ("hicp", "Інфляція, % р/р", "prc_hicp_manr", {"coicop": "CP00", "unit": "RCH_A"}),
    ("unemp", "Безробіття, %", "une_rt_m", {"s_adj": "SA", "age": "TOTAL", "sex": "T", "unit": "PC_ACT"}),
    ("gdp", "ВВП, % кв/кв", "namq_10_gdp", {"unit": "CLV_PCH_PRE", "s_adj": "SCA", "na_item": "B1GQ"}),
]


def eurostat(code, extra):
    q = [("format", "JSON"), ("lang", "EN"), ("lastTimePeriod", "2")] + list(extra.items()) + [("geo", g) for g in GEOS]
    d = json.loads(B.get(EUROSTAT + code + "?" + urllib.parse.urlencode(q), timeout=40))
    dims, size = d["id"], d["size"]
    geo_idx = d["dimension"]["geo"]["category"]["index"]
    time_idx = d["dimension"]["time"]["category"]["index"]
    times = sorted(time_idx, key=lambda k: time_idx[k])
    stride = {dim: math.prod(size[i + 1:]) for i, dim in enumerate(dims)}
    out = {}
    for g, gi in geo_idx.items():
        vals = []
        for tkey in times:
            pos = gi * stride["geo"] + time_idx[tkey] * stride["time"]
            v = d["value"].get(str(pos))
            vals.append((tkey, v))
        got = [(k, v) for k, v in vals if v is not None]
        if got:
            out[g] = {"v": got[-1][1], "per": got[-1][0], "prev": got[-2][1] if len(got) > 1 else None}
    return out


def macro():
    rows = []
    for key, name, code, extra in INDICATORS:
        got = B.attempt("eurostat:" + code, lambda c=code, e=extra: eurostat(c, e), {})
        for g in GEOS:
            if g in got:
                rows.append({"k": key, "n": name, "geo": g, "gn": GEONAME[g], **got[g], "src": "Eurostat"})
    dfr = B.attempt("ecb:dfr", lambda: B.ecb("FM/B.U2.EUR.4F.KR.DFR.LEV", "Ставка ЄЦБ", "%"))
    if dfr:
        rows.append({"k": "rate", "n": "Ставка ЄЦБ, %", "geo": "EA20", "gn": "Єврозона", "v": dfr["v"], "prev": dfr["prev"], "per": dfr["per"], "src": "ECB"})
    return rows


MARKET_FEEDS = [
    ("mnews", "MarketWatch", "https://feeds.content.dowjones.io/public/rss/mw_topstories"),
    ("mnews", "Bloomberg", "https://feeds.bloomberg.com/markets/news.rss"),
    ("mnews", "BBC Business", "https://feeds.bbci.co.uk/news/business/rss.xml"),
    ("mnews", "ECB", "https://www.ecb.europa.eu/rss/press.html"),
    ("mnews", "Капитал", "https://www.capital.bg/rss/"),
]


def market_news():
    items = []
    for cat, src, url in MARKET_FEEDS:
        items += B.attempt("rss:" + src, lambda u=url, c=cat, s=src: B.parse_feed(B.get(u), c, s, cap=12), [])
    return B.score_news(items)[:20]


# ---------------------------------------------------------------- tech radar
# category: (keywords in topics / description, icon, how to use it)
CATS = [
    ("agents", r"\bagent|mcp\b|model context protocol|autonomous|multi-agent", "robot", "Підключи як інструмент або MCP-сервер до Claude чи Codex і доручи йому задачі"),
    ("llm", r"\bllm|gpt|claude|gemini|transformer|inference|rag\b|embedding|prompt|fine-?tun|diffusion|\bai\b|machine learning|deep learning", "brain", "Запусти локально або через API й вбудуй у свій продукт чи пайплайн"),
    ("data", r"\bdata|etl|pipeline|sql|database|analytics|dataframe|warehouse|duckdb|postgres|vector", "database", "Використай для збору, чистки й аналізу даних у своїх пайплайнах"),
    ("automation", r"automation|workflow|n8n|zapier|scrap|crawler|browser|playwright|bot\b|rpa", "lightning", "Автоматизуй рутину: збір даних, звіти, інтеграції між сервісами"),
    ("devtools", r"\bcli\b|terminal|devtool|ide\b|editor|lint|debug|testing|build|compiler|git\b|vscode|neovim", "terminal-window", "Встав у свій робочий процес розробки: термінал, редактор, CI"),
    ("web", r"\bweb\b|react|nextjs|next\.js|frontend|css|ui\b|component|design system|svelte|vue", "browser", "Візьми як основу для інтерфейсу, сайту чи дашборду"),
    ("infra", r"kubernetes|docker|cloud|serverless|infra|devops|observability|monitoring|self-hosted|selfhosted", "cloud", "Розгорни у себе: self-hosted сервіс або інфраструктура"),
    ("security", r"security|vulnerab|pentest|privacy|encrypt|auth\b|password", "shield-check", "Перевір свої застосунки й дані на вразливості"),
    ("knowledge", r"knowledge|notes|obsidian|markdown|docs\b|documentation|wiki|second brain|pkm", "book-open", "Побудуй базу знань або документацію навколо своїх проєктів"),
    ("finance", r"finance|trading|stock|crypto|blockchain|defi|quant|portfolio", "coins", "Застосуй для аналізу ринків, портфеля чи фінансових даних"),
    ("media", r"video|audio|image|music|speech|tts|voice|3d\b|animation|camera", "film-strip", "Генеруй чи обробляй відео, звук і зображення для контенту"),
    ("mobile", r"\bios\b|android|mobile|swift|kotlin|flutter|react native", "device-mobile", "Використай у мобільному застосунку"),
]


def categorize(desc, topics, lang):
    text = " ".join([desc or "", " ".join(topics or []), lang or ""]).lower()
    for key, rx, icon, how in CATS:
        if re.search(rx, text):
            return key, icon, how
    return "other", "cube", "Переглянь README: швидкий старт і приклади"


def github_new(days, min_stars, n):
    since = (NOW - dt.timedelta(days=days)).strftime("%Y-%m-%d")
    q = urllib.parse.quote(f"created:>{since} stars:>{min_stars} fork:false archived:false")
    d = B.gh(f"/search/repositories?q={q}&sort=stars&order=desc&per_page={n}")
    out = []
    for r in d.get("items", []):
        desc = (r.get("description") or "").strip()
        if not desc or len(desc) < 12 or re.search(r"uncensored|jailbreak|crack|keygen|cheat|bypass|piracy|nsfw|hack(ed)? (account|password)", desc + " " + r["full_name"], re.I):
            continue
        created = B.when(r.get("created_at")) or NOW
        age = max(1.0, (NOW - created).total_seconds() / 86400)
        stars = int(r.get("stargazers_count") or 0)
        cat, icon, how = categorize(desc, r.get("topics"), r.get("language"))
        lic = ((r.get("license") or {}).get("spdx_id") or "").replace("NOASSERTION", "")
        out.append({"t": r["full_name"].split("/", 1)[-1], "o": r["full_name"].split("/", 1)[0], "u": r["html_url"], "d": desc[:200], "st": stars,
                    "pd": round(stars / age), "lang": r.get("language") or "", "lic": lic, "c": cat, "i": icon, "how": how, "age": int(age),
                    "ok": bool(lic) and stars >= 300})
    return out


def tech():
    repos = []
    for days, ms in ((7, 150), (30, 800), (90, 2500)):
        repos += B.attempt(f"github:new{days}", lambda d=days, m=ms: github_new(d, m, 60), [])
    seen, uniq = set(), []
    for r in sorted(repos, key=lambda r: -r["pd"]):
        if r["u"] in seen:
            continue
        seen.add(r["u"])
        uniq.append(r)
    feeds = [("product", "Product Hunt", "https://www.producthunt.com/feed"), ("product", "Show HN", "https://hnrss.org/show?points=80"),
("funding", "TechCrunch Fundraising", "https://techcrunch.com/category/fundraising/feed/"),
             ("funding", "Crunchbase News", "https://news.crunchbase.com/feed/"), ("funding", "Sifted", "https://sifted.eu/feed")]
    items = []
    for cat, src, url in feeds:
        items += B.attempt("rss:" + src, lambda u=url, c=cat, s=src: B.parse_feed(B.get(u), c, s, cap=15), [])
    items = B.score_news(items)
    return {"repos": uniq[:60], "products": [i for i in items if i["k"] == "product"][:20], "funding": [i for i in items if i["k"] == "funding"][:16]}


# ---------------------------------------------------------------- work
ROLE = re.compile(r"product (manager|owner|analyst|operations|ops)|\bpm\b|data analyst|business analyst|analytics|\bbi\b|business intelligence|"
                  r"automation|integration|data engineer|analytics engineer|knowledge|operations analyst|growth analyst|marketing analyst|"
                  r"product marketing|insights|revops|no-?code|product research|market research|research (manager|analyst)|economist|economic analyst|"
                  r"strategy analyst|growth manager|growth lead|ai (automation|solutions|operations|product)|workflow|process automation", re.I)
SKILLS = {"sql": 8, "python": 8, "excel": 4, "power bi": 6, "tableau": 5, "looker": 5, "analytics": 6, "analysis": 4, "product": 6, "roadmap": 4,
          "stakeholder": 3, "a/b": 4, "experiment": 3, "kpi": 4, "dashboard": 5, "etl": 5, "pipeline": 5, "api": 4, "integration": 5,
          "automation": 6, "zapier": 4, "make.com": 4, "n8n": 7, "airtable": 3, "notion": 3, "knowledge base": 5, "llm": 6, "ai": 3,
          "marketing": 4, "growth": 4, "forecast": 4, "econom": 5, "finance": 3, "statistics": 4, "data": 4, "crm": 3, "jira": 2,
          "english": 2, "saas": 3, "startup": 3, "b2b": 2, "fintech": 2, "agtech": 3, "agri": 3,
          # from the CV (product research, analytics, data and automation)
          "postgres": 6, "bigquery": 7, "looker studio": 4, "ga4": 4, "google analytics": 4, "market sizing": 6, "market research": 6,
          "financial model": 5, "cohort": 4, "benchmark": 3, "mvp": 5, "go-to-market": 4, "positioning": 4, "ux": 3, "b2c": 2,
          "e-commerce": 3, "legaltech": 4, "legal tech": 4, "agent": 4, "prompt": 3, "openai": 3, "claude": 3, "research": 4,
          "policy": 3, "workflow": 4, "orchestration": 4, "user research": 4, "discovery": 3, "sales": 2}
EU = re.compile(r"europe|\beu\b|emea|germany|deutschland|berlin|munich|münchen|hamburg|france|paris|spain|madrid|barcelona|portugal|lisbon|netherlands|amsterdam|"
                r"poland|warsaw|krak|czech|prague|austria|vienna|ireland|dublin|belgium|brussels|sweden|stockholm|denmark|copenhagen|finland|helsinki|"
                r"estonia|tallinn|latvia|riga|lithuania|vilnius|romania|bucharest|bulgaria|sofia|varna|italy|milan|greece|athens|cyprus|malta|luxembourg|"
                r"hungary|budapest|croatia|slovenia|slovakia|ukraine|kyiv|remote|anywhere|worldwide", re.I)
HOME = re.compile(r"remote|anywhere|worldwide|bulgaria|varna|sofia|europe|emea", re.I)  # CV: Varna, Bulgaria, remote
FX_EUR = {"EUR": 1.0, "USD": 0.93, "GBP": 1.17, "PLN": 0.23, "CHF": 1.05, "SEK": 0.087, "DKK": 0.134, "CZK": 0.04}


def eur_month(lo, hi, cur, period):
    """A salary range in EUR a month. period: year | month | hour."""
    rate = FX_EUR.get((cur or "EUR").upper())
    if not rate or not (lo or hi):
        return None, None
    k = {"year": 1 / 12, "month": 1, "hour": 160}.get(period or "year", 1 / 12)
    f = lambda v: round(v * rate * k) if v else None  # noqa: E731
    return f(lo), f(hi)


def parse_salary(text):
    """'$90,000 - $120,000', '€60k–80k', '4000-5000 EUR/month' -> (lo, hi, cur, period)."""
    if not text:
        return None, None, None, None
    t = text.replace(" ", " ").replace(",", "")
    cur = "EUR" if re.search(r"€|eur", t, re.I) else "USD" if re.search(r"\$|usd", t, re.I) else "GBP" if re.search(r"£|gbp", t, re.I) else "PLN" if re.search(r"pln|zł", t, re.I) else None
    nums = [float(x) * (1000 if k else 1) for x, k in re.findall(r"(\d+(?:\.\d+)?)\s*(k)?\b", t, re.I)]
    nums = [x for x in nums if x >= 15]
    if not nums or not cur:
        return None, None, None, None
    period = "hour" if re.search(r"hour|/h\b", t, re.I) else "month" if re.search(r"month|/mo|mon\b", t, re.I) or max(nums) < 20000 else "year"
    return min(nums), max(nums), cur, period


PENALTY = [(r"\bintern(ship)?\b|werkstudent|working student|praktikum|stage\b|apprenti", 45),
           (r"german[- ]speaking|deutsch|fluent (in )?german|french[- ]speaking|fluent (in )?french|dutch[- ]speaking|(m/w/d)", 30),
           (r"\b(staff|principal|head of|director|vp)\b", 18), (r"full[- ]?stack|backend|frontend|devops|sap\b", 15)]


CORE = re.compile(r"product manager|product owner|product research|market research|data analyst|business analyst|analytics|automation|ai workflow|integration|insights|growth", re.I)


def score_job(title, text):
    blob = (title + " " + text).lower()
    s = min(48, sum(w for k, w in SKILLS.items() if k in blob))  # long postings name many skills: cap them
    if ROLE.search(title):
        s += 25
    if CORE.search(title):
        s += 12
    for rx, minus in PENALTY:
        if re.search(rx, title, re.I) or (minus >= 30 and re.search(rx, text[:1500], re.I)):
            s -= minus
    return max(5, min(95, round(s * 1.05)))


def job(title, company, url, loc, text, src, ts, sal_text=None, lo=None, hi=None, cur=None, period=None):
    if not url or not url.startswith("https://") or not ROLE.search(title or ""):
        return None
    if loc and not EU.search(loc):
        return None
    body = B.clean(text or "")
    if not (lo or hi):
        lo, hi, cur, period = parse_salary(sal_text or "")
    if not (lo or hi):  # a salary line inside the posting itself
        m = re.search(r"(salary|compensation|gehalt|pay range|base pay)[^.\n]{0,90}", body, re.I)
        if m:
            lo, hi, cur, period = parse_salary(m.group(0))
    elo, ehi = eur_month(lo, hi, cur, period)
    if (elo and elo < 900) or (elo and ehi and ehi > elo * 3):  # a stray number in the text, not a salary range
        elo = ehi = None
    blob = (title + " " + body).lower()
    sk = [k for k, _ in sorted(SKILLS.items(), key=lambda kv: -kv[1]) if k in blob][:7]
    remote = bool(re.search(r"\bremote\b|remote-first|fully remote|home office", (loc or "") + " " + body[:1500], re.I))
    title = re.sub(r"\s*\|.*$", "", B.clean(title))  # "Role | Country | Remote" variants of one posting
    return {"t": title[:90], "co": B.clean(company)[:40], "u": url, "loc": B.clean(loc or "Remote")[:40], "src": src,
            "ts": int(ts or NOW.timestamp()), "rel": min(95, score_job(title, body[:4000]) + (6 if HOME.search(loc or "") else 0)), "smin": elo, "smax": ehi,
            "d": body[:1400], "sk": sk, "rm": remote}


SRC_COUNTS = {}


def jobs():
    out = []

    def arbeitnow():
        d = json.loads(B.get("https://www.arbeitnow.com/api/job-board-api"))
        return [job(j.get("title"), j.get("company_name"), j.get("url"), ("Remote, " if j.get("remote") else "") + (j.get("location") or ""), j.get("description"),
                    "Arbeitnow", j.get("created_at")) for j in d.get("data", [])]

    def remotive(cat):
        d = json.loads(B.get(f"https://remotive.com/api/remote-jobs?category={cat}&limit=80"))
        return [job(j.get("title"), j.get("company_name"), j.get("url"), j.get("candidate_required_location"), j.get("description"), "Remotive",
                    (B.when(j.get("publication_date")) or NOW).timestamp(), j.get("salary")) for j in d.get("jobs", [])]

    def himalayas():
        d = json.loads(B.get("https://himalayas.app/jobs/api?limit=100"))
        res = []
        for j in d.get("jobs", []):
            locs = ", ".join(j.get("locationRestrictions") or []) or "Worldwide"
            res.append(job(j.get("title"), j.get("companyName"), j.get("applicationLink") or j.get("guid"), locs, j.get("description") or j.get("excerpt"),
                           "Himalayas", j.get("pubDate"), None, j.get("minSalary"), j.get("maxSalary"), j.get("currency"), "year"))
        return res

    def jobicy():
        d = json.loads(B.get("https://jobicy.com/api/v2/remote-jobs?count=100&geo=europe"))
        return [job(j.get("jobTitle"), j.get("companyName"), j.get("url"), j.get("jobGeo"), j.get("jobDescription"), "Jobicy",
                    (B.when(j.get("pubDate")) or NOW).timestamp(), None, j.get("annualSalaryMin"), j.get("annualSalaryMax"), j.get("salaryCurrency"), "year")
                for j in d.get("jobs", [])]

    def dou(cat):
        raw = B.get("https://jobs.dou.ua/vacancies/feeds/?" + urllib.parse.urlencode({"category": cat}))
        items = B.parse_feed(raw, "job", "DOU", cap=40)
        return [job(i["t"].split(" в ")[0], (i["t"].split(" в ", 1) + [""])[1].split(",")[0], i["u"], "Remote, Україна/ЄС", i["t"], "DOU", i["ts"], i["t"]) for i in items]

    def wwr(cat):
        raw = B.get(f"https://weworkremotely.com/categories/{cat}.rss")
        raw = raw.decode("utf-8", "replace") if isinstance(raw, bytes) else raw
        res = []
        for it in re.findall(r"<item>(.*?)</item>", raw, re.S):
            g = lambda tag: (re.search(rf"<{tag}>(.*?)</{tag}>", it, re.S) or [None, ""])[1]  # noqa: E731
            t = B.clean(re.sub(r"<!\[CDATA\[|\]\]>", "", g("title")))
            co, _, ti = t.partition(": ")
            region = B.clean(g("region")) or "Anywhere in the World"
            when = B.when(B.clean(g("pubDate")))
            res.append(job(ti or t, co, B.clean(g("link")), region, B.clean(re.sub(r"<!\[CDATA\[|\]\]>", "", g("description"))), "We Work Remotely",
                           (when or NOW).timestamp()))
        return res

    for name, fn in [("wwr:product", lambda: wwr("remote-product-jobs")), ("wwr:management", lambda: wwr("remote-management-and-finance-jobs")),
                     ("arbeitnow", arbeitnow), ("remotive:product", lambda: remotive("product")), ("remotive:data", lambda: remotive("data")),
                     ("remotive:business", lambda: remotive("business")), ("himalayas", himalayas), ("jobicy", jobicy),
                     ("dou:pm", lambda: dou("Product Manager")), ("dou:analyst", lambda: dou("Analyst"))]:
        got = B.attempt("jobs:" + name, fn, [])
        SRC_COUNTS[name] = [len(got), sum(1 for j in got if j)]  # [read, kept after role/location filter]
        out += [j for j in got if j]
    seen, uniq = set(), []
    for j in sorted(out, key=lambda j: (-j["rel"], -j["ts"])):
        key = (j["t"].lower(), j["co"].lower())
        if key in seen or (NOW.timestamp() - j["ts"]) > 30 * 86400:
            continue
        seen.add(key)
        uniq.append(j)
    return uniq[:60]


BOARDS = [
    ("Wellfound", "https://wellfound.com/jobs", "Стартапи, видно раунд і команду"),
    ("Work at a Startup (YC)", "https://www.workatastartup.com/jobs", "Компанії Y Combinator"),
    ("EU-Startups Jobs", "https://jobs.eu-startups.com/", "Європейські стартапи"),
    ("Welcome to the Jungle", "https://www.welcometothejungle.com/en/jobs", "Європейські tech-компанії"),
    ("startup.jobs", "https://startup.jobs/", "Агрегатор вакансій стартапів"),
    ("Berlin Startup Jobs", "https://berlinstartupjobs.com/", "Стартапи Берліна"),
    ("Landing.jobs", "https://landing.jobs/jobs", "Tech-роботи в Європі"),
    ("Index Ventures jobs", "https://www.indexventures.com/startup-jobs", "Портфель фонду Index Ventures"),
    ("Arbeitnow", "https://www.arbeitnow.com/", "Англомовні роботи в Німеччині й ЄС"),
    ("Himalayas", "https://himalayas.app/jobs", "Remote з фільтром країн"),
    ("DOU", "https://jobs.dou.ua/vacancies/?category=Product%20Manager", "Українські й remote-вакансії"),
    ("LinkedIn: Product Analyst, ЄС", "https://www.linkedin.com/jobs/search/?keywords=product%20analyst&location=European%20Union", "Пошук LinkedIn"),
]


def write(name, obj):
    text = json.dumps({"schema": f"claude-{name}/1", "asOf": NOW.strftime("%Y-%m-%dT%H:%M:%SZ"), **obj}, ensure_ascii=False, separators=(",", ":"))
    if len(text.encode()) > 450_000:
        raise SystemExit(f"{name}.json too large")
    with open(os.path.join(OUTDIR, name + ".json"), "w", encoding="utf-8") as f:
        f.write(text)
    print(f"{name}.json bytes={len(text.encode())}")


def main():
    os.makedirs(OUTDIR, exist_ok=True)
    mk = B.attempt("markets", markets, [])
    write("markets", {"mk": mk, "macro": macro(), "news": market_news(), "failed": [f for f in FAILED if f.startswith(("market", "eurostat", "ecb", "nbu", "rss"))][:60]})
    t = tech()
    write("tech", {**t, "failed": [f for f in FAILED if f.startswith(("github", "rss"))][:30]})
    write("work", {"jobs": jobs(), "growing": t["funding"][:14], "boards": [{"n": n, "u": u, "d": d} for n, u, d in BOARDS], "proj": B.attempt("github", B.projects, []),
                   "failed": [f for f in FAILED if f.startswith(("jobs", "github"))][:30], "sources": SRC_COUNTS})
    print(f"markets={len(mk)} repos={len(t['repos'])} products={len(t['products'])} funding={len(t['funding'])}")
    print("failed:", *FAILED, sep="\n  ")


if __name__ == "__main__":
    main()
