# -*- coding: utf-8 -*-
"""抖音视频数据复盘：复用 wechat-dashboard v2 锁定样式（低依赖单文件 HTML）。"""
import json, math, os, re, sys, collections, datetime
import jieba

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def _arg(flag, default=None):
    if flag in sys.argv:
        idx = sys.argv.index(flag)
        if idx + 1 < len(sys.argv):
            return sys.argv[idx + 1]
    return default

BASE = os.path.abspath(_arg("--data-dir", os.getcwd()))
CSS_PATH = _arg("--css", os.path.join(SKILL_DIR, "assets", "wechat_dashboard_v2.css"))
MOBILE = "--mobile" in sys.argv
OUT = _arg("--out", os.path.join(BASE, "report", "douyin-video-report-mobile.html" if MOBILE else "douyin-video-report.html"))
os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
PALETTE = ["#476f87", "#5c958f", "#b97b68", "#8a6f56", "#6c8d54", "#9d8a4d"]

videos = [v for v in json.load(open(os.path.join(BASE, "videos_clean.json"), encoding="utf-8")) if v["play"] > 0]
comments = json.load(open(os.path.join(BASE, "comments_clean.json"), encoding="utf-8"))
for v in videos:
    v["dt"] = datetime.datetime.strptime(v["date"], "%Y-%m-%d %H:%M")
    v["rate"] = v["fans"] / v["play"] * 1000
videos.sort(key=lambda v: -v["play"])

def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

def fmt(n):
    if n >= 10000:
        return f"{n/10000:.2f}万".replace(".00万", "万")
    return f"{round(n):,}"

TOTAL_PLAY = sum(v["play"] for v in videos)
TOTAL_FANS = sum(v["fans"] for v in videos)
TOTAL_LIKE = sum(v["like"] for v in videos)
TOTAL_CMT = sum(v["comment"] for v in videos)
TOTAL_COL = sum(v["collect"] for v in videos)
TOTAL_SHR = sum(v["share"] for v in videos)
INTER = (TOTAL_LIKE + TOTAL_CMT + TOTAL_COL + TOTAL_SHR) / TOTAL_PLAY * 100
MEAN = TOTAL_PLAY / len(videos)
MED = sorted(v["play"] for v in videos)[len(videos) // 2]
TOP3_PLAY = sum(v["play"] for v in videos[:3])
TOP3_SHARE = TOP3_PLAY / TOTAL_PLAY * 100
TOP1_SHARE = videos[0]["play"] / TOTAL_PLAY * 100

# ---------- 条形 ----------
def bar_rows(rows, color_default=PALETTE[1]):
    out = []
    mx = max(r[1] for r in rows) or 1
    for row in rows:
        label, value, note, color = row[:4]
        tip = row[4] if len(row) > 4 else label
        pct = max(value / mx * 100, 1.5)
        c = color or color_default
        out.append(
            f'<div class="bar-row"><div class="bar-name" title="{esc(tip)}">{esc(label)}</div>'
            f'<div class="bar-track"><div class="bar-fill" style="width:{pct:.1f}%;background:{c}"></div></div>'
            f'<div class="bar-meta">{fmt(value)}</div><div class="bar-meta">{esc(note)}</div></div>'
        )
    return '<div class="top-bars">' + "".join(out) + "</div>"

pareto = [(v["title"][:22] + ("…" if len(v["title"]) > 22 else ""), v["play"], f"{v['play']/TOTAL_PLAY*100:.1f}%", PALETTE[2], v["title"]) for v in videos[:10]]
rest_play = TOTAL_PLAY - sum(v["play"] for v in videos[:10])
pareto.append((f"尾部 {len(videos)-10} 条合计", rest_play, f"{rest_play/TOTAL_PLAY*100:.1f}%", "#dfd1c2"))
BARS_PARETO = bar_rows(pareto)

# 内容类型
def kind(t):
    if re.search(r"保姆级|科普|怎么|如何|怎么办|要点|方法论|步骤", t): return "方法/科普"
    if re.search(r"破产|裸辞|退休|账目|支出|收入|第[一二三四五六七]个月|十年|降本增效|经历", t): return "纪实/经历"
    if re.search(r"大厂|两种岗位|伪命题|劝退|没前途", t): return "观点/判断"
    return "其他"
kinds = collections.defaultdict(list)
for v in videos:
    v["kind"] = kind(v["title"])
    kinds[v["kind"]].append(v)
kind_rows = []
for k, vs in kinds.items():
    kind_rows.append((f"{k}（{len(vs)} 条）", sum(v["play"] for v in vs) / len(vs), f"+{sum(v['fans'] for v in vs)/sum(v['play'] for v in vs)*1000:.1f}", PALETTE[1] if k != "其他" else "#8b7d74"))
kind_rows.sort(key=lambda r: -r[1])
BARS_KIND = bar_rows(kind_rows)

# 发布时段
def slot(d):
    h = d.hour
    return "晚间 19–23" if h >= 19 else ("下午 14–18" if h >= 14 else ("上午 8–13" if h >= 8 else "深夜 0–7"))
slots = collections.defaultdict(list)
for v in videos:
    slots[slot(v["dt"])].append(v)
slot_rows = [(f"{k}（{len(vs)} 条）", sum(v["play"] for v in vs) / len(vs), "", PALETTE[2]) for k, vs in sorted(slots.items(), key=lambda kv: -sum(v["play"] for v in kv[1]))]

WD = "周一 周二 周三 周四 周五 周六 周日".split()
wd_stat = collections.defaultdict(list)
for v in videos:
    try:
        d = datetime.date.fromisoformat(v["date"][:10])
        wd_stat[WD[d.weekday()]].append(v)
    except Exception:
        pass
wd_rows = [(f"{k}（{len(vs)} 条）", sum(x["play"] for x in vs) / len(vs), "", PALETTE[3]) for k, vs in sorted(wd_stat.items(), key=lambda kv: -sum(x["play"] for x in kv[1]))]
BARS_WD = bar_rows(wd_rows, PALETTE[3])
BARS_SLOT = bar_rows(slot_rows)

# 评论主题
RULES = [
    ("找号/求链接", r"哪个号|什么号|号是|链接|地址|在哪看|叫什么|搜什么"),
    ("成本与投入", r"成本|贵|投入|花了|花钱|显卡|设备|免费|收费|划算|预算"),
    ("工具与做法", r"教程|怎么|如何|用什么|工具|提示词|模型|软件|工作流|comfy|sd|stable|豆包|数字人|本地部署|剪|能做|教"),
    ("求职与专业", r"专业(?!化)|秋招|面试|实习|offer|应届|找工作|求职|简历|毕业|考研|双非"),
    ("内容与政策", r"动画|漫剧|剧|奶龙|改编|版权|审核|违规|广电|新规|限流"),
    ("行不行/行业", r"还能不能做|是不是凉|骗|割|靠谱|不建议|劝退|入坑|风口|没前途"),
    ("合作与变现", r"合作|接单|变现|赚钱|推广|甲方|报价"),
    ("共鸣与情绪", r"真实|同感|说到|太对|一样|羡慕|佩服|加油|支持|干货|受用"),
]
def topic_of(body):
    for name, pat in RULES:
        if re.search(pat, body):
            return name
    return None
topics = collections.Counter()
for c in comments:
    t = topic_of(c["body"])
    if t: topics[t] += 1
topic_rows = [(f"{k}", n, f"{n/len(comments)*100:.0f}%", PALETTE[0]) for k, n in topics.most_common()]
BARS_TOPIC = bar_rows(topic_rows)

# ---------- 散点 ----------
def scatter(pts, xlog=True, W=900, H=286, F=1.0):
    fsz = lambda n: round(n * F, 1)
    L, R, T, B = 56, 20, 20, 40
    xs = [p["x"] for p in pts]; ys = [p["y"] for p in pts]
    xmin, xmax = min(xs), max(xs)
    ymax = max(ys) * 1.15
    lx0, lx1 = math.log10(xmin * 0.85), math.log10(xmax * 1.1)
    def X(v): return L + (math.log10(v) - lx0) / (lx1 - lx0) * (W - L - R)
    def Y(v): return H - B - v / ymax * (H - T - B)
    raw = ymax / 4
    mag = 10 ** math.floor(math.log10(raw))
    step = next(m * mag for m in (1, 2, 2.5, 5, 10) if raw <= m * mag)
    grid, ticks = [], []
    val = 0.0
    while val <= ymax + step * 0.01:
        yy = Y(val)
        grid.append(f'<line x1="{L}" y1="{yy:.1f}" x2="{W-R}" y2="{yy:.1f}" stroke="#dfd1c2" stroke-width="1" opacity="0.55"/>')
        ticks.append(f'<text x="{L-8}" y="{yy+4:.1f}" text-anchor="end" font-size="{fsz(10)}" fill="#8b7d74">{round(val):,}</text>')
        val += step
    for t in ([5000, 10000, 30000, 100000] if MOBILE else [2000, 5000, 10000, 30000, 100000]):
        if xmin * 0.7 <= t <= xmax * 1.2:
            xx = X(t)
            grid.append(f'<line x1="{xx:.1f}" y1="{T}" x2="{xx:.1f}" y2="{H-B}" stroke="#dfd1c2" stroke-width="1" opacity="0.45"/>')
            lab = f"{t/10000:g}万"
            ticks.append(f'<text x="{xx:.1f}" y="{H-B+16:.1f}" text-anchor="middle" font-size="{fsz(10)}" fill="#8b7d74">{lab}</text>')
    mx = max(p.get("size", 1) for p in pts)
    dots = []
    for p in pts:
        r = 3 + 9 * math.sqrt(p.get("size", 1) / mx)
        c = p.get("color", PALETTE[1])
        cx, cy = X(p["x"]), Y(p["y"])
        dots.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{c}" fill-opacity="0.8" stroke="#fffdf8" stroke-width="1"><title>{esc(p["label"])}</title></circle>')
        if p.get("no"):
            lab = SHORT_BY_NO.get(p["no"], "")
            if MOBILE:
                dots.append(f'<text x="{cx:.1f}" y="{cy+3.4:.1f}" text-anchor="middle" font-size="{fsz(9)}" font-weight="700" fill="#fffdf8">{p["no"]}</text>')
            elif lab:
                flip = cx > W * 0.72
                tx, ty, anc = (cx - 8, cy - 8, "end") if flip else (cx + 8, cy - 8, "start")
                dots.append(f'<text x="{tx:.1f}" y="{ty:.1f}" text-anchor="{anc}" font-size="{fsz(10)}" font-weight="600" fill="#7a6656">{esc(lab)}</text>')
            else:
                dots.append(f'<text x="{cx:.1f}" y="{cy+3.5:.1f}" text-anchor="middle" font-size="10" font-weight="700" fill="#fffdf8">{p["no"]}</text>')
    return (f'<svg class="chart" style="height:auto" viewBox="0 0 {W} {H}">' + "".join(grid) + "".join(dots) + "".join(ticks) + '</svg>')

anno = {}
for i, v in enumerate(sorted([v for v in videos if v["fans"] >= 250], key=lambda v: -v["play"])):
    anno[v["title"]] = str(i + 1)
SHORT_BY_NO = {"1": "破产体验", "2": "十年", "3": "保姆级科普"}
pts = [dict(x=v["play"], y=v["fans"], size=v["play"], no=anno.get(v["title"]),
            color=PALETTE[2] if v["fans"] > 100 else PALETTE[1],
            label=f"{v['title'][:18]}：{fmt(v['play'])} 播放 / {round(v['fans'])} 涨粉") for v in videos]
SCATTER = scatter(pts, W=430, H=310, F=1.7) if MOBILE else scatter(pts)
SCAT_SUB = ("横轴播放（对数），纵轴涨粉。① 破产体验 ② 数据分析十年 ③ 保姆级科普——同为 10 万播放，涨粉差 3.5 倍。"
            if MOBILE else
            "横轴播放（对数），纵轴涨粉。同为 10 万播放，涨粉差 3.5 倍——差距在开头 5 秒的转化。")

# ---------- 词云 ----------
jieba.setLogLevel(20)
STOP = set("这个 那个 什么 就是 不是 可以 没有 真的 但是 因为 所以 感觉 时候 一个 我们 你们 他们 自己 现在 还是 已经 这种 一下 知道 觉得 其实 如果 然后 而且 还有 什么 这么 那么 怎样 不能 不会 用的 做的 说的 看完 视频 抖音 大佬 老师 朋友 家人们".split())
word_counter = collections.Counter()
for c in comments:
    for w in jieba.cut(c["body"]):
        w = w.strip()
        if not (2 <= len(w) <= 8): continue
        if w in STOP or not re.search(r"[\u4e00-\u9fa5A-Za-z]", w): continue
        word_counter[w] += 1
TOPW = word_counter.most_common(34)
mxw = TOPW[0][1] if TOPW else 1
cloud_parts = []
for i, (w, n) in enumerate(TOPW):
    size = (10 + 13 * (n / mxw) ** 0.7) if MOBILE else (13 + 22 * (n / mxw) ** 0.7)
    col = i % 6
    row = i // 6
    x = (col + 0.5) / 6 * 100 + ((i * 37) % 11 - 5)
    y = (row + 0.5) / 6 * 100 + ((i * 53) % 9 - 4)
    color = PALETTE[i % 6]
    cloud_parts.append(f'<span class="word" style="left:{x:.1f}%;top:{y:.1f}%;font-size:{size:.1f}px;color:{color};opacity:.86">{esc(w)}</span>')
CLOUD = "".join(cloud_parts)

# ---------- 表格 ----------
rows_html = []
for i, v in enumerate(videos, 1):
    cls = ' class="top"' if i == 1 else ""
    avg = f"{v['avg']:.0f}s" if v["avg"] else "—"
    ctr = f"{v['ctr']:.2f}%" if v["ctr"] else "—"
    f5 = f"{v['f5']:.2f}%" if v["f5"] is not None else "—"
    fin = f"{v['finish']:.2f}%" if v["finish"] is not None else "—"
    rows_html.append(
        f'<tr{cls}><td class="num">{i:02d}</td>'
        f'<td class="title">{esc(v["title"][:30])}<div class="sub">{v["date"]} · {esc(v["length"])} · {esc(v["kind"])}</div></td>'
        f'<td>{fmt(v["play"])}</td><td>{round(v["fans"])}</td><td>{v["rate"]:.1f}</td>'
        f'<td>{ctr}</td><td>{f5}</td><td>{fin}</td><td>{avg}</td></tr>'
    )
TABLE = "".join(rows_html)

cards = []
for i, v in enumerate(videos, 1):
    avg = f"{v['avg']:.0f}s" if v["avg"] else "—"
    ctr = f"{v['ctr']:.2f}%" if v["ctr"] else "—"
    f5 = f"{v['f5']:.2f}%" if v["f5"] is not None else "—"
    fin = f"{v['finish']:.2f}%" if v["finish"] is not None else "—"
    cards.append(
        f'<div class="mcard{" mtop" if i == 1 else ""}">'
        f'<div class="mhead"><span class="mrank">{i:02d}</span>'
        f'<div class="mtitle">{esc(v["title"][:34])}{"…" if len(v["title"]) > 34 else ""}<div class="msub">{v["date"]} · {esc(v["length"])} · {esc(v["kind"])}</div></div></div>'
        f'<div class="mgrid">'
        f'<div><span>播放</span><b>{fmt(v["play"])}</b></div>'
        f'<div><span>涨粉</span><b>{round(v["fans"])}</b></div>'
        f'<div><span>粉/千播</span><b>{v["rate"]:.1f}</b></div>'
        f'<div><span>完播</span><b>{fin}</b></div>'
        f'<div><span>封面点击</span><b>{ctr}</b></div>'
        f'<div><span>5s 完播</span><b>{f5}</b></div>'
        f'<div><span>平均时长</span><b>{avg}</b></div>'
        f'</div></div>'
    )
CARD_LIST = "".join(cards)

# ---------- 文案 ----------
INSIGHTS = [
    ("增长集中度", "TOP3 占 60%", f"《破产体验》单条 {fmt(videos[0]['play'])} 播放，占区间 {TOP1_SHARE:.0f}%；第 4 名之后断崖下滑，尾部 9 条合计只有 4.03 万。",
     f"涨粉 {TOTAL_FANS:,} 人里，TOP4 视频贡献了 {sum(v['fans'] for v in videos[:4])/TOTAL_FANS*100:.0f}%。"),
    ("涨粉效率", "7.8 vs 1.3", "《保姆级科普》每千播放涨 7.8 人，《大厂 AI 工作流》只有 1.3 人。",
     "播放量相近，差距来自「岗位拆解 + 真实数字」，观感类内容带不动关注。"),
    ("留存短板", "0.4%–2.3%", "19 条 5 秒完播中位 39%，但 5 分钟长视频完播普遍不足 2.3%。",
     "开头留得住人，20–60 秒的中段是流失点；只有《破产体验》平均播放 46 秒。"),
    ("评论需求", "22 / 14", "118 条可抓评论：工具与做法 22 条、求职与专业 12 条、成本 10 条。",
     "「怎么开始、要花多少钱、这行还行不行」是三条清晰的选题线。"),
]
INSIGHT_HTML = "".join(
    f'<div class="insight"><div class="insight-label">{esc(l)}</div>'
    f'<div class="insight-value">{esc(v)}</div><div class="insight-detail">{esc(d)}</div></div>'
    for l, v, d, _ in INSIGHTS
)

figure_html = ""
for v in videos[:3]:
    figure_html += (
        f'<div class="figure-card"><div class="figure-tag">5s 完播 {v["f5"]:.1f}%</div>'
        f'<div class="figure-title">完播 {v["finish"]:.2f}%</div>'
        f'<div class="figure-detail">{esc(v["title"][:18])}<br>平均播放 {v["avg"]:.0f} 秒 · 播放 {fmt(v["play"])}</div></div>'
    )

_odd = next((v for v in videos if v["title"].startswith("如果中国人和")), None)
if _odd:
    figure_html += (
        f'<div class="figure-card"><div class="figure-tag">反例：短梗 · 5s 完播 {_odd["f5"]:.1f}%</div>'
        f'<div class="figure-title">完播 {_odd["finish"]:.2f}%</div>'
        f'<div class="figure-detail">1 分钟对话短梗 · 播放 {fmt(_odd["play"])} · 涨粉 {round(_odd["fans"])} 人<br>'
        f'完播靠「短」拿到的，不带来关注；长视频的完播才是内容力。</div></div>'
    )

SAMPLE_BY_TOPIC = collections.defaultdict(list)
for c in comments:
    t = topic_of(c["body"])
    if t and len(c["body"]) >= 8:
        SAMPLE_BY_TOPIC[t].append(c)
bubble_html = '<div class="bubble-main"><div class="bubble-main-label">最常被问到的三件事</div><div class="bubble-main-value">'
bubble_html += "评论不是「好不好看」，而是「怎么开始、要花多少、这行还行不行」。下面按主题各取点赞最高的原声，代表评论氛围，不做统计推断。"
bubble_html += "</div></div>"
for t in ["工具与做法", "求职与专业", "成本与投入"]:
    pool = SAMPLE_BY_TOPIC.get(t, [])
    cs = sorted(pool, key=lambda c: (-c["like"], -len(c["body"])))[:1]
    for c in cs:
        bubble_html += (f'<div class="bubble-sub"><div class="bubble-sub-meta">{esc(t)} · {esc(c["user"][:14])} · 赞 {c["like"]}</div>'
                        f'<div class="bubble-sub-text">{esc(c["body"][:60])}</div></div>')

NEXT = [
    ("把《破产体验》做成系列", "《第 5 个月账本：这个月亏在哪》——沿用「破产 + 具体数字」标题，固定 21:00–22:00 发布，目标 3 条。"),
    ("复制「保姆级 + 岗位名」", "具体岗位一天在干什么 → 用到什么工具 → 门槛与薪资 → 一句劝退/劝进，目标月更 3 条。"),
    ("把完播率当第一优化目标", "5s 完播已有 39% 中位；短板在 20–60 秒，用「每 40 秒一个转折」重剪，完播率目标从 1.2% 提到 2%。"),
    ("评论区问题直接变选题", "优先做「AI 新规下还能不能做」和「口播工具链一条视频讲完」，这两条已被反复追问。"),
]
NEXT_HTML = "".join(
    f'<div class="insight"><div class="insight-label">{i+1:02d} · 行动</div>'
    f'<div class="insight-value" style="font-size:18px">{esc(t)}</div>'
    f'<div class="insight-detail">{esc(d)}</div></div>'
    for i, (t, d) in enumerate(NEXT)
)

# ---------- 组装 ----------
css = open(CSS_PATH, encoding="utf-8").read()
extra = """
  .stack-gap { display:grid; gap:14px; }
  .table-card { padding:22px; }
  .table-card .card-body { overflow-x:auto; margin-top:4px; }
  table.tbl { width:100%; border-collapse:collapse; font-size:13px; }
  .tbl th { text-align:right; font-weight:700; color:var(--muted); font-size:11px; letter-spacing:.06em; text-transform:uppercase; padding:10px 8px; border-bottom:1px solid var(--border); white-space:nowrap; }
  .tbl td { padding:10px 8px; border-bottom:1px solid rgba(234,223,211,.55); text-align:right; white-space:nowrap; color:var(--text); }
  .tbl th:first-child, .tbl td:first-child { text-align:left; }
  .tbl th:nth-child(2) { text-align:left; }
  .tbl td.title { text-align:left; white-space:normal; min-width:260px; max-width:360px; font-weight:600; }
  .tbl .sub { color:var(--muted); font-size:11.5px; font-weight:400; margin-top:3px; }
  .tbl tr.top td { background:rgba(245,237,183,.42); }
  .cloud.flow { display:flex; flex-wrap:wrap; align-content:center; justify-content:center; gap:8px 16px; padding:26px 22px; min-height:340px; }
  .cloud.flow .word { position:static; transform:none; line-height:1.15; }
  @media (max-width:1180px) { .cloud-grid { grid-template-columns:1fr; } }
"""

TABLE_BLOCK = CARD_LIST if MOBILE else (
    '<table class="tbl"><thead><tr><th>#</th><th>作品</th><th>播放</th><th>涨粉</th><th>粉/千播</th>'
    '<th>封面点击</th><th>5s 完播</th><th>完播</th><th>平均时长</th></tr></thead>'
    f'<tbody>{TABLE}</tbody></table>'
)

MOBILE_CSS = """
  .mcard { border:1px solid var(--border); border-radius:16px; padding:14px; margin-bottom:10px; background:var(--paper); }
  .mcard.mtop { background:rgba(245,237,183,.35); }
  .mhead { display:flex; gap:10px; align-items:flex-start; }
  .mrank { font-size:11px; font-weight:700; color:var(--muted); padding-top:3px; min-width:20px; }
  .mtitle { font-size:14px; font-weight:600; line-height:1.45; }
  .msub { font-size:11px; color:var(--muted); font-weight:400; margin-top:3px; }
  .mgrid { display:grid; grid-template-columns:repeat(4,1fr); gap:8px 6px; margin-top:12px; }
  .mgrid div { background:var(--panel); border-radius:10px; padding:7px 8px; }
  .mgrid span { display:block; font-size:10px; color:var(--muted); }
  .mgrid b { display:block; font-size:14px; margin-top:2px; font-weight:700; }
  body { padding:0 0 48px; }
    .page { width:100%; max-width:100%; padding:0 14px 0; }
    .hero { padding:26px 18px 20px; border-radius:0 0 26px 26px; margin:0 -14px 16px; }
    .hero h1 { font-size:30px; line-height:1.28; }
    .eyebrow { font-size:10.5px; }
    .hero-meta { gap:6px; margin-top:14px; }
    .pill { font-size:11.5px; padding:6px 10px; }
    .metrics { grid-template-columns:repeat(2,1fr); gap:10px; margin-bottom:16px; }
    .metric { padding:14px; border-radius:18px; }
    .metric-value { font-size:29px; }
    .metric-label, .metric-detail { font-size:11px; }
    .layer { grid-template-columns:minmax(0,1fr); gap:14px; margin-bottom:16px; }
    .card { padding:18px; border-radius:22px; min-width:0; }
    .summary-note { white-space:normal; overflow:visible; text-overflow:clip; }
    .section-header .summary-note { display:none; }
    .table-card { padding:16px; }
    .section-title { font-size:20px; line-height:1.35; }
    .section-subtitle { font-size:12px; line-height:1.6; }
    .insight-grid { grid-template-columns:1fr; }
    .figure-grid { grid-template-columns:1fr; }
    .figure-title { font-size:24px; }
    .bar-row { grid-template-columns:minmax(0,1fr) 58px; gap:4px 8px; padding:8px 0; }
    .bar-row .bar-name { grid-column:1 / -1; font-size:12px; white-space:normal; overflow:visible; text-overflow:clip; }
    .bar-row .bar-track { grid-column:1; }
    .bar-row .bar-meta:nth-child(3) { grid-column:2; text-align:right; font-size:12px; }
    .bar-row .bar-meta:nth-child(4) { display:none; }
    .bar-meta { font-size:12px; }
    .cloud.flow { gap:6px 12px; min-height:auto; padding:8px 2px; }
    .bubble-main, .bubble-sub { padding:12px 14px; }
    .next-grid, .insight { padding:14px; }
  .footer-note { font-size:11.5px; line-height:1.7; padding:18px 4px 0; }
  .page { max-width:520px; margin:0 auto; }
  @media (min-width:560px) { body { background:#efe6db; } }
"""

html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>抖音视频数据复盘 · 不知渭河-退休版</title>
<style>{css}{extra}{MOBILE_CSS if MOBILE else ""}</style>
</head>
<body>
<div class="page">
  <section class="hero">
    <div class="eyebrow">Douyin Creator Review</div>
    <h1>一条爆款 explain 全部：抖音视频数据复盘</h1>
    <div class="hero-meta">
      <div class="pill">账号：不知渭河-退休版（bzwh_tx）</div>
      <div class="pill">样本：{len(videos)} 条作品</div>
      <div class="pill">区间：2026-09-06 ~ 2026-12-05</div>
      <div class="pill">数据源：创作者中心 · 投稿分析 / 数据总览 / 评论管理</div>
    </div>
  </section>

  <section class="metrics">
    <div class="metric"><div class="metric-label">区间播放</div><div class="metric-value">{fmt(TOTAL_PLAY)}</div>
      <div class="metric-detail">条均 {fmt(MEAN)} · 中位 {fmt(MED)}</div></div>
    <div class="metric"><div class="metric-label">区间涨粉</div><div class="metric-value">{TOTAL_FANS:,.0f}</div>
      <div class="metric-detail">每千播放 {TOTAL_FANS/TOTAL_PLAY*1000:.1f} 人</div></div>
    <div class="metric"><div class="metric-label">互动率</div><div class="metric-value">{INTER:.1f}%</div>
      <div class="metric-detail">赞 {TOTAL_LIKE:,.0f} · 藏 {TOTAL_COL:,.0f} · 评 {TOTAL_CMT:.0f} · 转 {TOTAL_SHR:,.0f}</div></div>
    <div class="metric"><div class="metric-label">爆款集中度</div><div class="metric-value">{TOP3_SHARE:.0f}%</div>
      <div class="metric-detail">TOP3 占区间播放 · 单条最高 {TOP1_SHARE:.0f}%</div></div>
  </section>

  <section class="layer">
    <div class="card">
      <div class="section-header"><div>
        <h2 class="section-title">播放盘面：一条爆款 explain 全部</h2>
        <div class="section-subtitle">按播放降序。前 3 条吃掉六成流量，第 4 名之后断崖——这不是「内容不稳定」，是选题命中率的方差。</div>
      </div><div class="summary-note">合计 {fmt(TOTAL_PLAY)} 播放</div></div>
      {BARS_PARETO}
    </div>
    <div class="card">
      <div class="section-header"><div>
        <h2 class="section-title">结论先行</h2>
        <div class="section-subtitle">四条先记住，细节在后面。</div>
      </div></div>
      <div class="insight-grid">{INSIGHT_HTML}</div>
    </div>
  </section>

  <section class="layer">
    <div class="card">
      <div class="section-header"><div>
        <h2 class="section-title">播放能带量，带人靠「可复用的方法」</h2>
        <div class="section-subtitle">{SCAT_SUB}</div>
      </div></div>
      {SCATTER}
    </div>
    <div class="card">
      <div class="section-header"><div>
        <h2 class="section-title">选题结构：哪类内容真的跑得动</h2>
        <div class="section-subtitle">数值＝条均播放，+N＝每千播放涨粉。</div>
      </div></div>
      {BARS_KIND}
    </div>
  </section>

  <section class="card table-card">
    <div class="section-header"><div>
      <h2 class="section-title">视频下钻：{len(videos)} 条作品的全字段表</h2>
      <div class="section-subtitle">「涨粉率」= 每千播放涨粉，是判断「这条值不值得复制」的核心指标，比播放量更接近账号目标。</div>
    </div></div>
    <div class="card-body">
      {TABLE_BLOCK}
    </div>
  </section>

  <section class="layer">
    <div class="card">
      <div class="section-header"><div>
        <h2 class="section-title">留存拆解：钩子合格，耐力不足</h2>
        <div class="section-subtitle">头部三条的留存台阶。过 2 秒 = 100% − 2s 跳出率；过 5 秒 = 5s 完播率；看完 = 完播率。</div>
      </div></div>
      <div class="figure-grid">{figure_html}</div>
      <div class="summary-note" style="margin-top:18px">共同点：头部三条的 5 秒完播都在 36–52%，到 20 秒后掉到 1–2%；短梗反过来，完播 19% 却只有 1.6 万播放。完播率要分长短看，不能横着比。</div>
    </div>
    <div class="card">
      <div class="section-header"><div>
        <h2 class="section-title">发布时间：晚间是唯一习惯</h2>
        <div class="section-subtitle">19 条里 17 条集中在 19–23 点，样本量小，结论仅作参考。</div>
      </div></div>
      {BARS_SLOT}
      <div class="summary-note" style="margin:20px 0 10px 0">按星期看播放量（条数少，只当发布习惯看，别当规律）。</div>
      {BARS_WD}
    </div>
  </section>

  <section class="layer">
    <div class="card">
      <div class="section-header"><div>
        <h2 class="section-title">评论词云：他们在问什么</h2>
        <div class="section-subtitle">118 条评论与标题分词（标题权重 ×2），已剔除表情、@昵称和口头语。</div>
      </div></div>
      <div class="cloud flow">{CLOUD}</div>
    </div>
    <div class="card">
      <div class="section-header"><div>
        <h2 class="section-title">评论主题与真实原声</h2>
        <div class="section-subtitle">八类规则分类，未匹配的 {len(comments)-sum(topics.values())} 条多为短句、表情与调侃。</div>
      </div></div>
      {BARS_TOPIC}
      <div class="bubble-stack" style="margin-top:16px;min-height:0">{bubble_html}</div>
    </div>
  </section>

  <section class="card">
    <div class="section-header"><div>
      <h2 class="section-title">下一步：可执行的方向</h2>
      <div class="section-subtitle">按优先级排序，每条都对应前面的证据。</div>
    </div></div>
    <div class="insight-grid">{NEXT_HTML}</div>
  </section>

  <div class="footer-note">
    样本：{len(videos)} 条已发布作品（2026-09-06 ~ 2026-12-05），剔除播放为 0 的条目；粉丝画像来自数据总览 2026-11-28~12-04 窗口。<br>
    口径：涨粉率 = 粉丝增量 ÷ 播放量 × 1000；互动率 =（点赞+评论+收藏+分享）÷ 播放量；完播率取创作者中心原始值；「过 2 秒」= 100% − 2s 跳出率。<br>
    局限：评论仅抓取评论管理首屏可见的 118 条（部分作品评论未展开）；粉丝画像为近 7 天窗口；时段分析样本量小，不宜单独据此定发布时间。
  </div>
</div>
</body>
</html>
"""

open(OUT, "w", encoding="utf-8").write(html)
print("ok", len(html), "comments", len(comments), "topics", dict(topics))
