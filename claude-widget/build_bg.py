#!/usr/bin/env python3
"""Bulgarian study data for the Claude widget and the exercises page.

Sources (free, no key):
  - word frequency: hermitdave/FrequencyWords, Bulgarian 50k (OpenSubtitles 2018), CC-BY-SA
  - dictionary: Wiktionary via kaikki.org (wiktextract), CC-BY-SA: Bulgarian entries with POS, English glosses,
    forms and examples; Ukrainian translations through the translation tables of English entries
    (a Bulgarian and a Ukrainian word given for the same English sense).

Usage: build_bg.py OUTDIR FILTERED_JSONL
  FILTERED_JSONL: the lines of raw-wiktextract-data.jsonl that mention Bulgarian (made by grep in the workflow).
Writes OUTDIR/bg/index.json, bg/deck/NNN.json (250 words a page, most frequent first),
bg/abc/<letter>.json (every lemma by first letter, for search) and bg/grammar.json (copied).
"""
import collections
import datetime as dt
import json
import os
import re
import shutil
import sys
import urllib.request

FREQ = "https://raw.githubusercontent.com/hermitdave/FrequencyWords/master/content/2018/bg/bg_50k.txt"
STRESS = re.compile("[̀́̍̀́]")
CYR = re.compile(r"^[а-яѝ][а-яѝ\- ]*$")
POS = {"noun": "ім.", "verb": "дієсл.", "adj": "прикм.", "adv": "присл.", "pron": "займ.", "prep": "прийм.", "conj": "спол.", "num": "числ.",
       "particle": "част.", "intj": "виг.", "phrase": "фраза", "name": "ім. вл.", "det": "займ.", "article": "арт.", "prep_phrase": "фраза", "proverb": "прислів'я"}
PAGE = 250
SKIP_POS = {"character", "letter", "symbol", "romanization", "suffix", "prefix", "infix", "affix", "punct", "abbrev"}


def norm(w):
    return STRESS.sub("", w or "").strip().lower()


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "DailyDashClaudeFeed/1.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def gender(e):
    tags = set(e.get("tags") or [])
    for s in e.get("senses") or []:
        tags |= set(s.get("tags") or [])
    for h in e.get("head_templates") or []:
        x = " " + (h.get("expansion") or "") + " "
        if re.search(r" m(\b|asc)", x):
            tags.add("masculine")
        if re.search(r" f(\b|em)", x):
            tags.add("feminine")
        if re.search(r" n(\b|eut)", x):
            tags.add("neuter")
    for t, g in (("masculine", "ч"), ("feminine", "ж"), ("neuter", "с")):
        if t in tags:
            return g
    return ""


def aspect(e):
    tags = set(e.get("tags") or [])
    for s in e.get("senses") or []:
        tags |= set(s.get("tags") or [])
    return "недок." if "imperfective" in tags else "док." if "perfective" in tags else ""


def main(outdir, filtered):
    out = os.path.join(outdir, "bg")
    for sub in ("deck", "abc"):
        os.makedirs(os.path.join(out, sub), exist_ok=True)

    freq = {}
    for i, line in enumerate(get(FREQ).decode("utf-8").splitlines()):
        w = norm(line.split(" ")[0])
        if w and w not in freq:
            freq[w] = i + 1

    lemmas, form2lemma = {}, {}
    uk = collections.defaultdict(collections.Counter)
    enw = collections.defaultdict(collections.Counter)
    n_lines = 0
    with open(filtered, encoding="utf-8") as f:
        for line in f:
            n_lines += 1
            try:
                e = json.loads(line)
            except ValueError:
                continue
            lc = e.get("lang_code")
            if lc == "bg":
                w = norm(e.get("word"))
                if not w or not CYR.match(w):
                    continue
                senses = e.get("senses") or []
                real = [s for s in senses if not s.get("form_of") and s.get("glosses")]
                if e.get("pos") in SKIP_POS:
                    continue
                for s in senses:
                    for fo in s.get("form_of") or []:
                        form2lemma.setdefault(w, norm(fo.get("word")))
                if not real:
                    continue
                pos = POS.get(e.get("pos"), e.get("pos") or "")
                key = w + "|" + pos
                ent = lemmas.setdefault(key, {"w": w, "p": pos, "g": gender(e) if pos == "ім." else aspect(e) if pos == "дієсл." else "", "en": [], "ex": None})
                for s in real:
                    gl = s["glosses"][-1].strip()
                    if gl and gl not in ent["en"] and len(ent["en"]) < 3:
                        ent["en"].append(gl[:70])
                    for ex in s.get("examples") or []:
                        txt, tr = (ex.get("text") or "").strip(), (ex.get("english") or ex.get("translation") or "").strip()
                        if not ent["ex"] and txt and tr and len(txt) <= 90 and len(tr) <= 100:
                            ent["ex"] = [STRESS.sub("", txt), tr]
                for fm in e.get("forms") or []:
                    fw = norm(fm.get("form"))
                    if fw and CYR.match(fw) and fw != w:
                        form2lemma.setdefault(fw, w)
            elif lc == "en":
                trs = list(e.get("translations") or [])
                for s in e.get("senses") or []:
                    trs += s.get("translations") or []
                groups = collections.defaultdict(lambda: {"bg": [], "uk": []})
                for t in trs:
                    c = t.get("code") or t.get("lang_code")
                    if c in ("bg", "uk") and t.get("word"):
                        groups[t.get("sense") or ""][c].append(norm(t["word"]))
                for g in groups.values():
                    for b in g["bg"]:
                        enw[b][e.get("word", "")] += 1
                        for u in g["uk"]:
                            if u and not u.startswith("-") and not u.endswith("-") and len(u) > 1:
                                uk[b][u] += 1

    # rank: the best frequency of the lemma or of any of its forms
    lemma_words = {e["w"] for e in lemmas.values()}
    best = {}
    for form, r in freq.items():
        lem = form if form in lemma_words else form2lemma.get(form, form)
        best[lem] = min(best.get(lem, 10 ** 9), r)
    items = []
    for ent in lemmas.values():
        w = ent["w"]
        u = [x for x, _ in uk[w].most_common(3) if x and x != w]
        if not u and not ent["en"]:
            continue
        item = {"r": best.get(w, 0), "w": w, "p": ent["p"], "g": ent["g"], "uk": u, "en": ent["en"][:2] or [x for x, _ in enw[w].most_common(2)]}
        if ent["ex"]:
            item["ex"] = ent["ex"]
        items.append(item)

    ranked = sorted([i for i in items if i["r"]], key=lambda i: (i["r"], i["w"]))
    seen, deck = set(), []
    for i in ranked:  # 1 card a word: the most common part of speech first
        if i["w"] in seen:
            continue
        seen.add(i["w"])
        deck.append(i)
    for n in range(0, len(deck), PAGE):
        with open(os.path.join(out, "deck", f"{n // PAGE:03d}.json"), "w", encoding="utf-8") as f:
            json.dump({"page": n // PAGE, "from": n + 1, "words": deck[n:n + PAGE]}, f, ensure_ascii=False, separators=(",", ":"))

    by = collections.defaultdict(list)
    for i in sorted(items, key=lambda i: (i["w"], i["r"] or 10 ** 9)):
        by[i["w"][0]].append({k: i[k] for k in ("w", "p", "g", "uk", "en", "r") if i.get(k)})
    for letter, lst in by.items():
        with open(os.path.join(out, "abc", f"{letter}.json"), "w", encoding="utf-8") as f:
            json.dump(lst, f, ensure_ascii=False, separators=(",", ":"))

    here = os.path.dirname(os.path.abspath(__file__))
    shutil.copy(os.path.join(here, "bg_grammar.json"), os.path.join(out, "grammar.json"))
    idx = {"schema": "claude-bg/1", "asOf": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "words": len(items), "deck": len(deck), "pageSize": PAGE, "pages": (len(deck) + PAGE - 1) // PAGE,
           "withUk": sum(1 for i in items if i["uk"]), "letters": {k: len(v) for k, v in sorted(by.items())},
           "sources": ["Wiktionary via kaikki.org (CC-BY-SA)", "hermitdave/FrequencyWords bg 2018 (CC-BY-SA)"],
           "note": "Ukrainian is matched through English Wiktionary translation tables: probable (0.5–0.8), check unusual ones."}
    with open(os.path.join(out, "index.json"), "w", encoding="utf-8") as f:
        json.dump(idx, f, ensure_ascii=False, separators=(",", ":"))
    print(f"lines={n_lines} lemmas={len(items)} deck={len(deck)} withUk={idx['withUk']} pages={idx['pages']}")
    if len(deck) < 1000:
        raise SystemExit("too few words: keeping the previous data")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
