// Daily Dash pulse: news worth reading from many sites, markets with sector moves, post ideas from the day's news, vacancies reviewed against the CV, agents' work in repos.
// Data: the hourly GitHub Action of the dailydash repo (claude-widget/build_feed.py) writes 1 JSON on the branch claude-widget-data.
// Post ideas and reviewed vacancies come each morning from a scheduled task, as this widget's data.json (storage "data").
const FEED = "https://raw.githubusercontent.com/mcharniuk1-spec/dailydash/claude-widget-data/artifacts/claude/widget-feed.json";
const DASH = "https://claude.ai/artifact/Cd6rKFKD5ZuMXRbhasHNxe";
const TOPICS = [["world", "Світ", "globe", "#4DA3FF", 3], ["economy", "Економіка", "coins", "#3DDC84", 5], ["ukraine", "Україна", "flag", "#FFD23F", 8],
  ["bulgaria", "Болгарія", "map-pin", "#FF8A66", 11], ["culture", "Культура", "ticket", "#FF7ADB", 2], ["startups", "Стартапи", "rocket", "#B794FF", 6], ["trends", "Тренди", "fire", "#2EE6D6", 9]];
const ALL = ["all", "Головне", "newspaper", "#F4F4F0", 4], TOPIC = Object.fromEntries([ALL, ...TOPICS].map(x => [x[0], x]));
const TABS = [["news", "Новини", "newspaper"], ["mk", "Ринки", "chart-line"], ["ideas", "Ідеї", "lightbulb"], ["jobs", "Робота", "briefcase"], ["proj", "Проєкти", "git-commit"]];
// VoiceOver labels, whole texts: a tab [its name, open, next], a sticker [chosen, not chosen], the topic key, a DOT topic.
const TABL = { news: ["Новини", "Новини, відкрито", "Новини, далі Ринки"], mk: ["Ринки", "Ринки, відкрито", "Ринки, далі Ідеї"], ideas: ["Ідеї", "Ідеї, відкрито", "Ідеї, далі Робота"],
  jobs: ["Робота", "Робота, відкрито", "Робота, далі Проєкти"], proj: ["Проєкти", "Проєкти, відкрито", "Проєкти, далі Новини"] };
const STICKL = { all: ["Головне", "Головне, не вибрано"], world: ["Світ", "Світ, не вибрано"], economy: ["Економіка", "Економіка, не вибрано"], ukraine: ["Україна", "Україна, не вибрано"],
  bulgaria: ["Болгарія", "Болгарія, не вибрано"], culture: ["Культура", "Культура, не вибрано"], startups: ["Стартапи", "Стартапи, не вибрано"], trends: ["Тренди", "Тренди, не вибрано"] };
const NEXTL = { all: "Тема: Головне, далі Світ", world: "Тема: Світ, далі Економіка", economy: "Тема: Економіка, далі Україна", ukraine: "Тема: Україна, далі Болгарія",
  bulgaria: "Тема: Болгарія, далі Культура", culture: "Тема: Культура, далі Стартапи", startups: "Тема: Стартапи, далі Тренди", trends: "Тема: Тренди, далі Головне" };
const DOTL = { world: "Світ", science: "Наука", culture: "Культура", sports: "Спорт", finance: "Фінанси", economy: "Економіка", business: "Бізнес", bulgaria: "Болгарія", ukraine: "Україна", ai: "AI", tech: "Технології" };
const DOTICON = { world: "globe", science: "brain", culture: "ticket", sports: "trophy", finance: "coins", economy: "coins", business: "briefcase", bulgaria: "map-pin", ukraine: "flag", ai: "lightbulb", tech: "lightbulb" };
const SKIP = ["EURCHF=X", "USDJPY=X", "^FTSE", "^VIX"];   // the feed's rows that the widget leaves out, so that a list keeps 28 rows at most
const MAXT = 66, PER = 4;   // headlines of up to 66 characters show whole in 2 lines; 4 a topic keep every item in 1 list

const FULL = { maxWidth: "infinity", maxHeight: "infinity" };
const dice = seed => () => (seed = (seed * 16807) % 2147483647) / 2147483647;
const draw = (d, w, h, paint) => Path({ d, width: w, height: h, ...paint });
const burst = (n = 13, inner = 0.34, seed = 4) => { const r = dice(seed), d = [], m = Math.max(3, Math.min(48, Math.round(n))), k = Math.max(0.05, Math.min(0.45, inner));
  for (let i = 0; i < m * 2; i++) { const a = Math.PI * (i + (i % 2 ? 0 : (r() - 0.5) * 0.5)) / m - Math.PI / 2, q = i % 2 ? k * (0.92 + r() * 0.16) : 0.5 - r() * 0.09; d.push([i ? "L" : "M", 0.5 + Math.cos(a) * q, 0.5 + Math.sin(a) * q]); }
  return [...d, ["Z"]]; };
const outlined = (d, w, h, fill, edge, t = 3, ...kids) => ZStack({ width: w, height: h }, draw(d, w, h, { fill: edge }), draw(d, Math.max(1, w - t * 2), Math.max(1, h - t * 2), { fill }), kids);
const G = "#0A0A0A", INK = "#F4F4F0", GRAY = "#F4F4F0B3", MUTED = "#F4F4F08C", ACC = "#FFD23F", UP = "#3DDC84", DOWN = "#FF6B6B", DARK = "#111111";
const t = (s, font, weight, o = {}) => Text(String(s), { font, weight, color: INK, lineLimit: 1, ...o });
const second = (s, font = 13, o = {}) => t(s, font, "regular", { color: GRAY, ...o });
const LEFT = { textAlign: "leading", maxWidth: "infinity", frameAlign: "leading" };
// lines that a text needs at a size in a width, with room to spare
const lines = (s, size, w) => Math.max(1, Math.ceil(String(s).length * size * 0.58 / (w * 0.9)));
// The torn sheet: a thin ragged line just inside the edge, 1 Path.
const torn = (W, H, inset = 9) => { const w = W - inset * 2, h = H - inset * 2, r = dice(17), step = Math.max(9, (w + h) * 2 / 170), d = [], j = () => (r() - 0.5) * 3;
  const side = (x0, y0, x1, y1, nx, ny) => { const n = Math.max(2, Math.round(Math.hypot(x1 - x0, y1 - y0) / step)); for (let i = 0; i < n; i++) { const q = i / n, o = i ? j() : 0; d.push([d.length ? "L" : "M", (x0 + (x1 - x0) * q + nx * o) / w, (y0 + (y1 - y0) * q + ny * o) / h]); } };
  side(1.5, 1.5, w - 1.5, 1.5, 0, 1); side(w - 1.5, 1.5, w - 1.5, h - 1.5, 1, 0); side(w - 1.5, h - 1.5, 1.5, h - 1.5, 0, 1); side(1.5, h - 1.5, 1.5, 1.5, 1, 0);
  return draw([...d, ["Z"]], w, h, { stroke: { color: INK, opacity: 0.55 }, lineWidth: 1, lineCap: "round" }); };
// A boom sticker: the topic's color in a spiky burst, its icon in black. edge: the white die-cut outline of a chosen topic.
const sticker = (k, s, on = true, edge = on) => { const [, name, ic, color, seed] = TOPIC[k] || ALL;
  return ZStack({ width: s, height: s, opacity: on ? 1 : 0.45, label: (STICKL[k] || STICKL.all)[on ? 0 : 1] }, edge ? outlined(burst(11, 0.4, seed), s, s, color, INK, 2.5) : draw(burst(11, 0.4, seed), s, s, { fill: color }),
    Icon(ic, { font: 17, style: "fill", color: DARK })); };
const pct = (v, unit) => v == null ? "–" : (v > 0 ? "+" : v < 0 ? "−" : "±") + Math.abs(v).toFixed(unit === "pp" ? 2 : Math.abs(v) >= 10 ? 1 : 2) + (unit === "pp" ? " п.п." : unit === "pt" ? "" : "%");
const tone = v => v > 0 ? UP : v < 0 ? DOWN : GRAY;
const arrow = v => Icon(v > 0 ? "arrow-up-right" : v < 0 ? "arrow-down-right" : "minus", { font: 17, color: tone(v), label: v > 0 ? "росте" : v < 0 ? "падає" : "без змін" });
const num = (v, loc) => v == null ? "–" : new Intl.NumberFormat(loc, { maximumSignificantDigits: Math.abs(v) >= 1000 ? 6 : 4 }).format(v);
const ago = (ts, now) => { const m = Math.max(1, Math.round((now / 1000 - ts) / 60)); return m < 60 ? m + " хв" : m < 1440 ? Math.round(m / 60) + " год" : Math.round(m / 1440) + " дн"; };
const plural = (n, one, few, many) => { const a = n % 10, b = n % 100; return n + " " + (a === 1 && b !== 11 ? one : a >= 2 && a <= 4 && (b < 12 || b > 14) ? few : many); };
const pick = (o, f, d) => (o && o[f]) || d;
const fitTone = p => p >= 70 ? UP : p >= 50 ? ACC : GRAY;
const ok = u => typeof u === "string" && /^https:\/\/[^\/?#]/.test(u);
const str = (v, n) => typeof v === "string" ? v.slice(0, n) : "";
// The morning feed: post ideas from the day's news and vacancies reviewed against the CV.
const morning = () => { const d = storage.get("data", null), x = { ideas: [], jobs: [], fat: 0 };
  if (!d || typeof d !== "object") return x;
  x.fat = Date.parse(d.at) || 0;
  if (Array.isArray(d.ideas)) x.ideas = d.ideas.filter(i => i && typeof i.t === "string" && i.t).slice(0, 8).map(i => ({ t: str(i.t, 96), a: str(i.a, 110), f: str(i.f, 14), s: str(i.s, 22), u: ok(i.u) ? i.u : "" }));
  if (Array.isArray(d.jobs)) x.jobs = d.jobs.filter(j => j && typeof j.t === "string" && j.t).slice(0, 10).map(j => ({ t: str(j.t, 64), co: str(j.co, 26), p: typeof j.p === "number" ? Math.round(j.p) : null, r: str(j.r, 96), u: ok(j.u) ? j.u : "" }));
  return x; };

widget = {
  layout: 2,
  initialState: { f: null, at: 0, tab: {}, topic: {} },
  refreshMinutes: 60,
  async load(ctx) {
    const x = morning();
    const r = await fetch(FEED);
    if (!r.ok) throw new Error("HTTP " + r.status + " for widget-feed.json: " + (await r.text()).slice(0, 200));
    const d = await r.json();
    if (!d || !Array.isArray(d.news) || !Array.isArray(d.mk)) throw new Error("widget-feed.json: unexpected shape");
    const all = d.news.filter(n => n && n.t && String(n.t).length <= MAXT && ok(n.u) && TOPIC[n.k]).map(n => ({ t: String(n.t), u: n.u, s: String(n.s || "").replace(/^Тренди /, "").slice(0, 22), k: n.k, ts: +n.ts || 0, sc: +n.sc || 0 }));
    const news = TOPICS.flatMap(([k]) => all.filter(n => n.k === k).sort((a, b) => b.sc - a.sc).slice(0, PER)).sort((a, b) => b.sc - a.sc);   // the best of each topic, best first
    const mk = d.mk.filter(m => m && m.n && !SKIP.includes(m.id)).slice(0, 26).map(m => ({ g: String(m.g || ""), id: String(m.id || ""), n: String(m.n), v: typeof m.v === "number" ? m.v : null, ch: typeof m.ch === "number" ? m.ch : null, unit: m.unit || "", d: String(m.d || "") }));
    for (const m of (d.macro || []).slice(0, 2)) if (m && m.n) mk.push({ g: "macro", id: "", n: String(m.n), v: typeof m.v === "number" ? m.v : null, ch: null, unit: String(m.unit || ""), d: String(m.per || "") });
    const proj = (d.proj || []).filter(p => p && p.r).slice(0, 12).map(p => ({ r: String(p.r), m: String(p.m || ""), ag: (p.ag || []).map(String).slice(0, 3).join(", ") || String(p.a || ""), n: +p.n || 0, ts: +p.ts || 0, u: ok(p.u) ? p.u : "https://github.com/mcharniuk1-spec/" + p.r }));
    const dot = d.dot && d.dot.cats ? { cur: +d.dot.current || 0, ctx: +d.dot.context || 0, cats: Object.entries(d.dot.cats).map(([k, v]) => [k, +v.c || 0]).slice(0, 8) } : null;
    ctx.state.f = { news, mk, proj, dot, ...x };
    ctx.state.at = ctx.now;
  },
  actions: {
    async refresh(ctx) { await widget.load(ctx); },
    tab(ctx, args) { ctx.state.tab = { ...ctx.state.tab, [ctx.family]: args.to }; },
    topic(ctx, args) { const cur = pick(ctx.state.topic, ctx.family, "all"); ctx.state.topic = { ...ctx.state.topic, [ctx.family]: cur === args.to ? "all" : args.to }; },
  },
  leftOut: { small: ["refresh", "topic"] },   // small turns tabs and pages; topics and refresh live in medium and up
  render(ctx) {
    const W = ctx.width, H = ctx.height, f = ctx.family, F = ctx.state.f, now = ctx.now, loc = ctx.locale, wide = f === "extraWide", xl = f === "extraLarge";
    const shell = (...kids) => ZStack({ containerBackground: { linear: [G, G] }, fullBleed: true, padding: 0, tint: ACC, color: INK, design: "rounded", lineGap: 3, ...FULL }, torn(W, H),
      VStack({ align: "leading", spacing: 0, padding: 20, ...FULL }, kids));
    if (!F) return shell(HStack({ spacing: 8 }, sticker("world", 48), f === "small" ? null : [sticker("economy", 48), sticker("trends", 48)]), Spacer(),
      t("Новини дня", f === "small" ? 17 : 28, "bold", LEFT), second(ctx.loadError ? "Немає даних" : "Завантаження", 15, { padding: { top: 4 } }));
    const ideas = F.ideas || [], jobs = F.jobs || [], fat = F.fat || 0;
    const tab = wide ? pick(ctx.state.tab, f, "mk") : pick(ctx.state.tab, f, "news"), topic = pick(ctx.state.topic, f, "all");
    const stale = now - ctx.state.at > 150 * 60000, staleText = size => stale ? Text({ date: ctx.state.at, style: "relative", font: size, color: MUTED }) : null;
    // The morning's day beside its lists; past 2 missed runs its age in place of it.
    const fday = fat ? new Date(fat).toLocaleDateString(loc, { day: "numeric", month: "short" }) : "";
    const oldMorning = size => fat ? second(fday, size, { color: MUTED, fixedSize: true }) : null;
    const dayTag = !fat ? "" : now - fat > 47 * 3600000 ? " · давні" : " · " + new Date(fat).toLocaleDateString(loc, { day: "numeric", month: "short" });
    // In every first picture: once 2 morning runs are missed, the age of the ideas and vacancies.
    const morningAge = size => fat && now - fat > 47 * 3600000 ? second("ідеї " + fday, size, { color: MUTED, fixedSize: true }) : null;
    const again = Button({ action: "refresh" }, Icon("arrow-clockwise", { label: "Оновити", font: 17, color: GRAY, width: 32, height: 32, frameAlign: "trailing" }));
    const stories = F.news.filter(n => topic === "all" || n.k === topic);
    const order = ["idx", "sec", "fx", "cmd", "crypto", "rate", "macro"], markets = order.flatMap(g => F.mk.filter(x => x.g === g).sort((a, b) => g === "sec" ? (b.ch ?? 0) - (a.ch ?? 0) : 0));
    const mk = id => F.mk.find(m => m.id === id);
    const empty = s => second(s, 15, { ...LEFT, maxHeight: "infinity", frameAlign: "topLeading" });
    // A headline: whole, in the topic's color when all topics show; with meta, the source and its age under it.
    const newsRows = (w, avail, meta) => { const L = Math.max(1, ...stories.map(n => lines(n.t, 13, w))), n = Math.max(1, Math.floor(avail / (L * 15.6 + (meta ? 36 : 16)))), rh = avail / n;
      return stories.map(n => Link(n.u, VStack({ align: "leading", spacing: 4, height: rh, maxWidth: "infinity", frameAlign: "leading" },
        t(n.t, 13, "semibold", { lineLimit: L, lineGap: 0, color: topic === "all" ? TOPIC[n.k][3] : INK, ...LEFT }), meta ? second(n.s + " · " + ago(n.ts, now), 13, { color: MUTED, ...LEFT }) : null))); };
    // A market: its name, the last value (where there is room), the day's change with an arrow in green or red. A macro figure: its value.
    const mkRow = (rh, value) => m => Link(m.id && !/^NBU/.test(m.id) ? "https://finance.yahoo.com/quote/" + encodeURIComponent(m.id) : m.g === "macro" ? "https://data.ecb.europa.eu/" : "https://bank.gov.ua/ua/markets/exchangerates",
      HStack({ spacing: 8, height: rh, maxWidth: "infinity" }, t(m.n.replace(/ \(НБУ\)$/, ""), 15, "semibold", { minScale: 0.87, ...LEFT }), value || m.g === "macro" ? second(num(m.v, loc) + (m.g === "macro" ? m.unit : ""), 15, { fixedSize: true, monospacedDigit: true }) : null,
        m.g === "macro" ? null : HStack({ spacing: 4, width: 88, frameAlign: "trailing" }, t(pct(m.ch, m.unit), 15, "bold", { color: tone(m.ch), monospacedDigit: true, fixedSize: true }), arrow(m.ch))));
    const projLines = w => Math.max(1, ...F.proj.map(p => lines(p.m, 13, w)));
    const projRow = (rh, L) => p => Link(p.u, VStack({ align: "leading", spacing: 4, height: rh, maxWidth: "infinity", frameAlign: "leading" },
      t(p.r + " · " + plural(p.n, "коміт", "коміти", "комітів") + " · " + ago(p.ts, now), 13, "semibold", LEFT), second(p.m, 13, { lineLimit: L, ...LEFT }), second(p.ag, 13, { color: MUTED, ...LEFT })));
    // A post idea: its hook in yellow, with full the angle under it, then the format and the news it comes from. It opens that news.
    const ideaRows = (w, avail, full) => { const L = Math.max(1, ...ideas.map(i => lines(i.t, 13, w))), A = full ? Math.min(2, Math.max(1, ...ideas.map(i => lines(i.a, 13, w)))) : 0;
      const n = Math.max(1, Math.floor(avail / (L * 15.6 + A * 15.6 + 15.6 + (full ? 30 : 22)))), rh = avail / n;
      return ideas.map(i => { const body = VStack({ align: "leading", spacing: 4, height: rh, maxWidth: "infinity", frameAlign: "leading" },
        t(i.t, 13, "semibold", { lineLimit: L, lineGap: 0, color: ACC, ...LEFT }), full && i.a ? second(i.a, 13, { lineLimit: A, lineGap: 0, ...LEFT }) : null,
        second((i.f ? i.f + " · " : "") + (i.s || "новина дня"), 13, { color: MUTED, ...LEFT }));
        return i.u ? Link(i.u, body) : body; }); };
    // A vacancy: the fit with the CV in its color, the role, the company; with full the review under it. It opens the posting.
    const jobRows = (w, avail, full) => { const L = Math.max(1, ...jobs.map(j => lines(j.t, 13, w - 52))), R = full ? Math.min(2, Math.max(1, ...jobs.map(j => lines(j.r, 13, w)))) : 0;
      const n = Math.max(1, Math.floor(avail / (L * 15.6 + R * 15.6 + 15.6 + (full ? 30 : 22)))), rh = avail / n;
      return jobs.map(j => { const body = VStack({ align: "leading", spacing: 4, height: rh, maxWidth: "infinity", frameAlign: "leading" },
        HStack({ align: "top", spacing: 8 }, t(j.p == null ? "–" : j.p + "%", 13, "bold", { color: fitTone(j.p), width: 44, monospacedDigit: true }), t(j.t, 13, "semibold", { lineLimit: L, lineGap: 0, ...LEFT })),
        second(j.co, 13, { color: MUTED, padding: { leading: 52 }, ...LEFT }), full && j.r ? second(j.r, 13, { lineLimit: R, lineGap: 0, ...LEFT }) : null);
        return j.u ? Link(j.u, body) : body; }); };
    // The top bar: the tab buttons, the tab's name, refresh. Each keeps its place in each tab.
    const tabKeys = only => HStack({ spacing: 6 }, only.map(([k, name, icon]) => Button({ action: "tab", args: { to: k } }, Icon(icon, { label: TABL[k][k === tab ? 1 : 0], font: 17, color: k === tab ? DARK : INK, width: 32, height: 32,
      background: k === tab ? ACC : "clear", cornerRadius: 10, border: k === tab ? null : { color: { color: INK, opacity: 0.35 }, width: 1 } }))));
    // The topic switch: the sticker of the topic shown; a tap goes on to the next one. Hidden (dim, in its slot) where news does not show.
    const keys = [ALL, ...TOPICS].map(x => x[0]), next = keys[(keys.indexOf(topic) + 1) % keys.length], nextTab = TABS[(TABS.findIndex(x => x[0] === tab) + 1) % TABS.length][0];
    const topicKey = off => Button({ action: "topic", args: { to: next }, hidden: off }, ZStack({ width: 32, height: 32, label: NEXTL[topic] || NEXTL.all }, sticker(topic, 32, true, false)));
    const bar = (only, which) => HStack({ spacing: 10, height: 40 }, tabKeys(only), t(TABS.find(x => x[0] === which)[1], 17, "bold", { accentable: true, minScale: 0.75, ...LEFT }), again);
    const stickerRow = () => HStack({ spacing: 8, height: 32 }, TOPICS.map(([k]) => Button({ action: "topic", args: { to: k } }, sticker(k, 32, topic === "all" || topic === k, topic === k))));
    const sectors = h => { const sec = F.mk.filter(m => m.g === "sec" && m.ch != null).sort((a, b) => b.ch - a.ch), up = sec.filter(m => m.ch > 0).length;
      return VStack({ align: "leading", spacing: 6, height: h, label: "Сектори США за день" }, HStack({ spacing: 8 }, t("Сектори США", 15, "semibold"), t(up + " ↑", 15, "bold", { color: UP }), t(sec.length - up + " ↓", 15, "bold", { color: DOWN }), Spacer(), staleText(15) || morningAge(13)),
        sec.length ? Chart({ type: "bar", data: sec.map(m => ({ x: m.id, y: m.ch, color: tone(m.ch) })), xAxis: false, yAxis: false, barRadius: 3, height: h - 26, maxWidth: "infinity" }) : second("Немає даних", 15)); };
    const pulse = () => HStack({ spacing: 8, height: 40 }, [["^GSPC", "S&P 500"], ["EURUSD=X", "EUR/USD"], ["BTC-USD", "Bitcoin"], ["BZ=F", "Brent"]].filter(([id]) => mk(id)).map(([id, name]) =>
      VStack({ align: "leading", spacing: 6, maxWidth: "infinity" }, second(name, 13), t(pct(mk(id).ch, mk(id).unit), 13, "bold", { color: tone(mk(id).ch), monospacedDigit: true }))));
    const dotBars = h => { const c = F.dot ? F.dot.cats : [], most = Math.max(1, ...c.map(x => x[1]));
      return VStack({ align: "leading", spacing: 6, height: h }, Link(DASH, HStack({ spacing: 6, height: 32 }, t("DOT: " + (F.dot ? plural(F.dot.cur, "новина", "новини", "новин") + " сьогодні" : "–"), 15, "semibold"), Icon("arrow-up-right", { font: 17, color: ACC }), staleText(15) || morningAge(13))),
        HStack({ align: "bottom", spacing: 6, maxHeight: "infinity", label: "Матеріали DOT за темами" }, c.map(([k, v]) => VStack({ spacing: 2, maxWidth: "infinity" }, Spacer({ minLength: 0 }),
          Capsule({ fill: v ? (TOPIC[k] || ALL)[3] : { color: INK, opacity: 0.18 }, width: 10, height: Math.max(8, v / most * (h - 86)) }), t(v, 13, "semibold", { monospacedDigit: true }), Icon(DOTICON[k] || "note", { font: 17, color: GRAY, label: DOTL[k] || "Інша тема" }))))); };
    const jobsHead = () => plural(jobs.length, "вакансія", "вакансії", "вакансій") + " за CV · " + jobs.filter(j => j.p >= 70).length + " від 70%";
    // small: 1 item a page (a story in its topic's color, a market with its arrow, an idea, a vacancy, a project); the key at the bottom left turns to the next tab, the page buttons stand at the right.
    if (f === "small") { const h = H - 64, [, name, icon] = TABS.find(x => x[0] === tab), top = { align: "leading", height: h, maxWidth: "infinity", frameAlign: "topLeading" };
      const rows = tab === "mk" ? markets.map(m => VStack({ spacing: 4, ...top }, second("Ринки", 13), t(m.n.replace(/ \(НБУ\)$/, ""), 15, "semibold", { minScale: 0.87, ...LEFT }),
          m.g === "macro" ? t(num(m.v, loc) + m.unit, 20, "bold") : HStack({ spacing: 6 }, t(pct(m.ch, m.unit), 20, "bold", { color: tone(m.ch), monospacedDigit: true }), arrow(m.ch))))
        : tab === "ideas" ? ideas.map(i => VStack({ spacing: 2, ...top }, second("Ідея" + dayTag, 13), t(i.t, 13, "semibold", { lineLimit: 4, lineGap: 0, color: ACC, ...LEFT })))
        : tab === "jobs" ? jobs.map(j => VStack({ spacing: 2, ...top }, t((j.p == null ? "–" : j.p + "%") + " за CV", 15, "bold", { color: fitTone(j.p) }), t(j.t, 13, "semibold", { lineLimit: 4, lineGap: 0, ...LEFT })))
        : tab === "proj" ? F.proj.map(p => VStack({ spacing: 4, ...top }, t(p.r, 15, "semibold", { minScale: 0.87, ...LEFT }), second(plural(p.n, "коміт", "коміти", "комітів") + " · " + ago(p.ts, now), 13, LEFT)))
        : F.news.map(n => VStack({ spacing: 2, ...top }, morningAge(13), t(n.t, 13, "regular", { lineLimit: fat && now - fat > 47 * 3600000 ? 4 : 5, lineGap: 0, color: TOPIC[n.k][3], ...LEFT })));
      return shell(ZStack({ align: "bottomLeading", ...FULL }, List({ id: "s-" + tab, spacing: 0 }, rows.length ? rows : [second(tab === "ideas" || tab === "jobs" ? "Прийдуть зранку" : "Немає даних", 15, { height: h, ...LEFT })]),
        Button({ action: "tab", args: { to: nextTab } }, Icon(icon, { label: TABL[tab][2], font: 17, color: DARK, width: 32, height: 32, background: ACC, cornerRadius: 10 })))); }
    // medium: a column of 3 keys at the left (next tab, next topic, refresh); the list of the tab at the right.
    if (f === "medium") { const lw = W - 40 - 44, h = H - 72, head = (...kids) => Header({ height: 32 }, kids), [, name, icon] = TABS.find(x => x[0] === tab);
      const side = VStack({ spacing: 8, width: 32 }, Button({ action: "tab", args: { to: nextTab } }, Icon(icon, { label: TABL[tab][2], font: 17, color: DARK, width: 32, height: 32, background: ACC, cornerRadius: 10 })),
        topicKey(tab !== "news"), again);
      const body = tab === "mk" ? List({ id: "mk-m", spacing: 0 }, head(t("Ринки", 15, "semibold", LEFT), staleText(15) || morningAge(13)),markets.map(mkRow(h / 2, false)))
        : tab === "ideas" ? (ideas.length ? List({ id: "ideas-m", spacing: 0 }, head(t("Ідеї", 15, "semibold", LEFT), oldMorning(15)), ideaRows(lw, h, false)) : VStack({ align: "leading", spacing: 4, ...FULL }, t("Ідеї для постів", 15, "semibold"), empty("Прийдуть з ранковим оновленням")))
        : tab === "jobs" ? (jobs.length ? List({ id: "jobs-m", spacing: 0 }, head(t("Вакансії", 15, "semibold", LEFT), oldMorning(15)), jobRows(lw, h, false)) : VStack({ align: "leading", spacing: 4, ...FULL }, t("Вакансії за CV", 15, "semibold"), empty("Прийдуть з ранковим оновленням")))
        : tab === "proj" ? List({ id: "proj-m", spacing: 0 }, head(t("Проєкти за 3 дні", 15, "semibold", LEFT)), F.proj.map(projRow(h, Math.min(2, projLines(lw)))))
        : List({ id: "news-m-" + topic, spacing: 0 }, head(t(TOPIC[topic][1], 15, "semibold", LEFT), staleText(15) || morningAge(13)), newsRows(lw, h, true));
      return shell(HStack({ align: "top", spacing: 12, ...FULL }, side, body)); }
    // large, extraLarge, extraWide: the tab's own hero part, then its list.
    const panel = (which, w, h) => {
      if (which === "news") { const avail = h - 44 - (xl ? 52 : 0) - 32;
        return VStack({ align: "leading", spacing: 12, maxWidth: "infinity", maxHeight: "infinity" }, stickerRow(), xl ? pulse() : null,
          List({ id: "news-" + f + "-" + topic, spacing: 0 }, Header({ height: 32 }, t(TOPIC[topic][1] + (morningAge(13) || stale ? "" : " · " + plural(stories.length, "новина", "новини", "новин")), 17, "semibold", LEFT), staleText(17) || morningAge(13)), newsRows(w, avail, false))); }
      if (which === "mk") { const ch = xl ? 120 : 70, avail = h - ch - 12 - 24, n = Math.max(3, Math.floor(avail / 36));
        return VStack({ align: "leading", spacing: 12, maxWidth: "infinity", maxHeight: "infinity" }, sectors(ch), List({ id: "mk-" + f, spacing: 0 }, markets.map(mkRow(avail / n, true)))); }
      if (which === "ideas") return ideas.length ? List({ id: "ideas-" + f, spacing: 0 }, Header({ height: 32 }, t("Ідеї для постів", 17, "semibold", { minScale: 0.8, ...LEFT }), oldMorning(15)), ideaRows(w, h - 32 - 24, xl || wide))
        : VStack({ align: "leading", spacing: 4, ...FULL }, t("Ідеї для постів", 17, "semibold"), empty("Прийдуть з ранковим оновленням"));
      if (which === "jobs") return jobs.length ? List({ id: "jobs-" + f, spacing: 0 }, Header({ height: 32 }, t("Вакансії за CV", 17, "semibold", { minScale: 0.8, ...LEFT }), oldMorning(15)), jobRows(w, h - 32 - 24, xl || wide))
        : VStack({ align: "leading", spacing: 4, ...FULL }, t("Вакансії за CV", 17, "semibold"), empty("Прийдуть з ранковим оновленням"));
      const bh = xl ? 140 : 96, avail = h - bh - 12 - 24, L = Math.min(2, projLines(w)), n = Math.max(1, Math.floor(avail / (L * 18.6 + 46)));
      return VStack({ align: "leading", spacing: 12, maxWidth: "infinity", maxHeight: "infinity" }, dotBars(bh),
        F.proj.length ? List({ id: "proj-" + f, spacing: 0 }, F.proj.map(projRow(avail / n, L))) : empty("Немає комітів за 3 дні")); };
    if (wide) { const cw = (W - 40 - 32) / 2, h = H - 40, side = tab === "news" ? "mk" : tab;
      return shell(HStack({ align: "top", spacing: 32, ...FULL }, VStack({ width: cw, maxHeight: "infinity" }, panel("news", cw, h)),
        VStack({ align: "leading", spacing: 12, width: cw, maxHeight: "infinity" }, bar(TABS.slice(1), side), panel(side, cw, h - 52)))); }
    return shell(VStack({ align: "leading", spacing: 12, ...FULL }, bar(TABS, tab), panel(tab, W - 40, H - 40 - 52)));
  },
  extraWide: ctx => widget.render(ctx),
  lockScreen: {
    circular: ctx => { const m = ctx.state.f && ctx.state.f.mk.find(x => x.id === "^GSPC");
      return VStack({ spacing: 0 }, Icon(m && m.ch < 0 ? "trend-down" : "trend-up", { font: 15, label: "S&P 500" }), Text(m ? pct(m.ch) : "–", { font: 13, weight: "bold", lineLimit: 1, minScale: 0.6 })); },
    rectangular: ctx => { const F = ctx.state.f, m = id => F && F.mk.find(x => x.id === id), line = (id, name) => m(id) ? name + " " + pct(m(id).ch) : name + " –";
      return VStack({ align: "leading", spacing: 0, maxWidth: "infinity", frameAlign: "leading" }, Text("Ринки за день", { font: 15, weight: "semibold", lineLimit: 1 }),
        Text(line("^GSPC", "S&P 500"), { font: 15, lineLimit: 1, minScale: 0.6 }), Text(line("BTC-USD", "Bitcoin"), { font: 15, lineLimit: 1, minScale: 0.6, color: "secondary" })); },
    inline: ctx => { const m = ctx.state.f && ctx.state.f.mk.find(x => x.id === "^GSPC"); return Text(m ? "S&P 500 " + pct(m.ch) : "Ринки за день", { lineLimit: 1 }); },
  },
};
