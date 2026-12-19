#!/usr/bin/env python3
"""Generate the self-hosted SVG cards for github.com/WhoIsR.

Pure stdlib: scrapes the public contributions calendar (no PAT needed), reads the
REST API for profile/repos/languages, writes assets/stats/*.svg.
Run locally:  python stats/make_cards.py
In Actions:   GITHUB_TOKEN is picked up from env for authenticated API calls.
"""
import base64
import datetime as dt
import json
import os
import re
import urllib.request

LOGIN = "WhoIsR"
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "stats")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
UA = "WhoIsR-profile-cards"
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace"

# palette (mirrors assets/hero-city.svg / hero-city.html)
C = {
    "ink": "#f1f5f9", "body": "#cbd5e1", "muted": "#94a3b8", "dim": "#64748b",
    "sky": "#7dd3fc", "indigo": "#818cf8", "blue": "#60a5fa", "amber": "#fbbf24",
    "green": "#34d399", "panel": "#0d1730", "line": "#2b3a5e",
}


def api(path):
    req = urllib.request.Request("https://api.github.com" + path, headers={
        "User-Agent": UA, "Accept": "application/vnd.github+json",
        **({"Authorization": "Bearer " + TOKEN} if TOKEN else {}),
    })
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())


def fetch(url, binary=False):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
    return data if binary else data.decode("utf-8", "replace")


def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def parse_contrib_html(html):
    cells = re.findall(r'data-date="([\d-]+)"[^>]*id="(contribution-day-component-\d+-\d+)"[^>]*data-level="(\d)"', html)
    tips = dict(re.findall(r'for="(contribution-day-component-\d+-\d+)"[^>]*>([^<]*)</tool-tip>', html))
    days = {}
    for date, cid, _lvl in cells:
        m = re.search(r"(\d+)\s+contribution", tips.get(cid, ""))
        days[date] = int(m.group(1)) if m else 0
    return days


def collect():
    profile = api(f"/users/{LOGIN}")
    repos = api(f"/users/{LOGIN}/repos?per_page=100&sort=pushed")
    today = dt.date.today()
    created = dt.date.fromisoformat(profile["created_at"][:10])

    days = {}
    for year in range(created.year, today.year + 1):
        html = fetch(f"https://github.com/users/{LOGIN}/contributions?from={year}-01-01&to={year}-12-31")
        for d, n in parse_contrib_html(html).items():
            if created.isoformat() <= d <= today.isoformat():
                days[d] = n

    total = sum(days.values())
    cutoff = (today - dt.timedelta(days=364)).isoformat()
    last_year = sum(n for d, n in days.items() if d >= cutoff)

    # streaks
    cur = 0
    d = today
    while days.get(d.isoformat(), 0) > 0:
        cur += 1
        d -= dt.timedelta(days=1)
    best, best_range, run, start = 0, ("", ""), 0, None
    for ds in sorted(days):
        if days[ds] > 0:
            if run == 0:
                start = ds
            run += 1
            if run > best:
                best, best_range = run, (start, ds)
        else:
            run = 0
    best_day, best_day_n = max(days.items(), key=lambda kv: kv[1])
    active = sum(1 for n in days.values() if n > 0)

    # languages (bytes per repo)
    lang_bytes = {}
    for r in sorted(repos, key=lambda x: -x["size"])[:30]:
        if r["size"] <= 0 or r["fork"]:
            continue
        try:
            langs = api(f"/repos/{r['full_name']}/languages")
        except Exception:
            continue
        for k, v in langs.items():
            lang_bytes[k] = lang_bytes.get(k, 0) + v
    stars = sum(r["stargazers_count"] for r in repos)
    avatar = fetch(profile["avatar_url"] + "&s=200", binary=True)

    return {
        "profile": profile, "repos": repos, "days": days, "today": today,
        "created": created, "total": total, "last_year": last_year, "cur": cur,
        "best": best, "best_range": best_range, "best_day": best_day,
        "best_day_n": best_day_n, "active": active, "lang_bytes": lang_bytes,
        "stars": stars, "avatar_b64": base64.b64encode(avatar).decode(),
    }


# ---------- shared svg bits ----------
STARS = [(48, 34, 1.2), (126, 62, 1), (212, 28, 1.3), (332, 48, 1), (410, 22, 1.4),
         (508, 58, 1), (596, 30, 1.2), (688, 52, 1), (762, 24, 1.3), (836, 66, 1),
         (170, 92, 1), (556, 90, 1.1), (742, 96, 1.1), (286, 76, 1)]
SKYLINE = [(0, 262, 44, 78), (48, 288, 34, 52), (86, 250, 30, 90), (120, 276, 52, 64),
           (176, 240, 26, 100), (206, 282, 46, 58), (256, 268, 38, 72), (298, 286, 30, 54),
           (332, 252, 42, 88), (378, 276, 34, 64), (416, 262, 52, 78), (472, 288, 28, 52),
           (504, 246, 36, 94), (544, 274, 46, 66), (594, 260, 32, 80), (630, 284, 44, 56),
           (678, 252, 30, 88), (712, 270, 48, 70), (764, 286, 36, 54), (804, 258, 40, 82),
           (848, 280, 36, 60)]
WIN_SEED = [(0.2, 0.25), (0.55, 0.35), (0.3, 0.55), (0.7, 0.6), (0.45, 0.75), (0.25, 0.82)]


CSS = """<style>
@keyframes tw{0%,100%{opacity:.2}50%{opacity:.95}}
@keyframes win{0%,100%{opacity:.28}40%{opacity:.85}55%{opacity:.35}72%{opacity:.7}}
@keyframes blink{0%,49%{opacity:1}50%,100%{opacity:0}}
@keyframes pulse{0%,100%{opacity:.4}50%{opacity:1}}
@keyframes glow{0%,100%{opacity:.6}50%{opacity:1}}
@keyframes spin{to{transform:rotate(360deg)}}
@keyframes sweep{0%{transform:translateX(-90px)}100%{transform:translateX(660px)}}
@keyframes shine{0%{transform:translateX(-70px)}100%{transform:translateX(560px)}}
@keyframes hm{0%,100%{opacity:.5}10%{opacity:1}26%{opacity:.5}}
@keyframes bar{0%,100%{transform:scaleX(.86)}50%{transform:scaleX(1)}}
</style>"""


def defs(w, h, extra=""):
    return (f'<defs><linearGradient id="p" x1="0" y1="0" x2="1" y2="1">'
            f'<stop offset="0" stop-color="#0a1327"/><stop offset="0.55" stop-color="#0d1730"/>'
            f'<stop offset="1" stop-color="#160f36"/></linearGradient>'
            f'<clipPath id="cp"><rect x="1" y="1" width="{w-2}" height="{h-2}" rx="16"/></clipPath>{extra}</defs>')


def bg(w, h, sky=True, moon=True, seed=0):
    out = [f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="16" fill="url(#p)" stroke="{C["line"]}" stroke-width="1.5"/>']
    if sky:
        out.append('<g clip-path="url(#cp)">')
        for i, (x, y, r) in enumerate(STARS):
            if x < w - 20 and y < h - 20:
                dur = 2.4 + (i % 5) * 0.6
                delay = -((i * 0.9) % 4)
                out.append(f'<circle class="st" cx="{x}" cy="{y}" r="{r}" fill="#cfe0ff" opacity="{0.45:.2f}" '
                           f'style="animation:tw {dur:.1f}s ease-in-out infinite;animation-delay:{delay:.2f}s"/>')
        if moon:
            out.append(f'<circle cx="{w-56}" cy="42" r="13" fill="#cfdcf5" opacity=".3" style="animation:glow 4s ease-in-out infinite"/>')
            out.append(f'<circle cx="{w-56}" cy="42" r="12" fill="#cfdcf5" opacity=".8" mask="url(#moon)"/>')
        out.append('</g>')
    return "".join(out)


def moon_def(w):
    return (f'<mask id="moon"><rect x="0" y="0" width="{w}" height="400" fill="white"/>'
            f'<circle cx="{w-51}" cy="38" r="11" fill="black"/></mask>')


def skyline(w, h, top):
    out = ['<g clip-path="url(#cp)">']
    for bi, (x, y, bw, bh) in enumerate(SKYLINE):
        if x > w:
            continue
        by = top + (y - 262) * 0.55
        out.append(f'<rect x="{x}" y="{by:.1f}" width="{bw}" height="{h - by:.1f}" fill="#060b17"/>')
        for k, (fx, fy) in enumerate(WIN_SEED):
            if (x + k * 5) % 3 == 0:
                continue
            dur = 2.6 + ((bi + k) % 4) * 0.9
            delay = -(((bi * 7 + k * 3) % 9) * 0.33)
            out.append(f'<rect class="wn" x="{x + bw * fx:.1f}" y="{by + 7 + (h - by) * fy * 0.55:.1f}" width="2.4" height="3" fill="#fbbf24" opacity=".55" '
                       f'style="animation:win {dur:.1f}s linear infinite;animation-delay:{delay:.2f}s"/>')
    out.append('</g>')
    return "".join(out)


def star_svg(w, h, body, extra_defs=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'font-family="{MONO}">' + CSS + defs(w, h, moon_def(w) + extra_defs) + body + '</svg>')


_OD_ID = [0]


def odometer(x, baseline, font, text, color, dur=8.0):
    """Slot-counter: each digit column spins 0-9 then lands on its value, fades, repeats."""
    _OD_ID[0] += 1
    cid = f"od{_OD_ID[0]}"
    adv = font * 0.6
    lh = font
    w = len(text) * adv + 12
    top = baseline - font * 0.82
    out = [f'<clipPath id="{cid}"><rect x="{x - 5}" y="{top:.1f}" width="{w:.1f}" height="{font * 1.06:.1f}"/></clipPath>']
    for i, ch in enumerate(text):
        d = int(ch)
        rows = 10 + d + 1
        T = (10 + d) * lh
        cx = x + i * adv
        out.append(f'<g clip-path="url(#{cid})"><g opacity="0">')
        out.append(f'<animate attributeName="opacity" dur="{dur}s" repeatCount="indefinite" '
                   f'values="0;1;1;0;0" keyTimes="0;0.03;0.84;0.88;1"/>')
        out.append(f'<animateTransform attributeName="transform" type="translate" dur="{dur}s" repeatCount="indefinite" '
                   f'values="0 0;0 {-T:.1f};0 {-T:.1f};0 0;0 0" keyTimes="0;0.18;0.85;0.94;1"/>')
        for k in range(rows):
            out.append(f'<text x="{cx:.1f}" y="{baseline + k * lh:.1f}" fill="{color}" font-size="{font}" font-weight="700">{k % 10}</text>')
        out.append('</g></g>')
    return "".join(out)


def fmt_range(rng):
    a, b = rng
    if not a:
        return ""
    da, db = dt.date.fromisoformat(a), dt.date.fromisoformat(b)
    if da == db:
        return da.strftime("%b %d")
    if da.month == db.month:
        return f"{da.strftime('%b %d')}–{db.day}"
    return f"{da.strftime('%b %d')} – {db.strftime('%b %d')}"


# ---------- card 1: profile ----------
def card_profile(d):
    W, H = 880, 224
    p = d["profile"]
    name = p.get("name") or LOGIN
    joined = d["created"].strftime("%b %Y")
    out = [bg(W, H)]
    out.append(skyline(W, H, 196))
    # avatar (gently bobbing)
    out.append('<g><animateTransform attributeName="transform" type="translate" values="0 0;0 -2.6;0 0" dur="4.2s" repeatCount="indefinite"/>')
    out.append('<circle cx="92" cy="96" r="47" fill="#0b1730" stroke="#818cf8" stroke-width="2"/>')
    out.append(f'<image href="data:image/png;base64,{d["avatar_b64"]}" x="50" y="54" width="84" height="84" clip-path="url(#av)"/>')
    out.append('<path d="M92 49 A47 47 0 0 1 125.2 62.8" fill="none" stroke="#7dd3fc" stroke-width="2.6" stroke-linecap="round" '
               'style="transform-origin:92px 96px;animation:spin 6s linear infinite"/>')
    out.append('</g>')
    out.append(f'<text x="158" y="84" fill="{C["ink"]}" font-size="30" font-weight="700">{esc(name)}</text>')
    out.append(f'<text x="158" y="106" fill="{C["sky"]}" font-size="15">@{LOGIN}</text>')
    out.append(f'<text x="158" y="127" fill="#7b8aa3" font-size="12.5">Indonesia  ·  joined {joined}</text>')
    # right counters
    out.append(
        f'<text x="846" y="84" text-anchor="end" font-size="13" fill="{C["muted"]}">'
        f'<tspan fill="{C["amber"]}" font-weight="700">{len(d["repos"])}</tspan> repos'
        f'  ·  <tspan fill="{C["amber"]}" font-weight="700">{p["followers"]}</tspan> followers'
        f'  ·  <tspan fill="{C["amber"]}" font-weight="700">{d["stars"]}</tspan> stars</text>')
    out.append(f'<text x="704" y="104" font-size="12" fill="{C["dim"]}">whoisr@localhost:~$</text>')
    out.append(f'<rect x="846" y="92" width="6.5" height="12" fill="{C["sky"]}" opacity=".85" style="animation:blink 1s steps(1) infinite"/>')
    # tagline
    out.append(f'<text x="46" y="163" font-size="14" fill="{C["muted"]}">Building systems that are useful, understandable, maintainable.</text>')
    # focus chips
    chips = ["Software Engineering", "IT Governance", "Artificial Intelligence", "Automation"]
    cx = 46
    for ci, ch in enumerate(chips):
        wch = len(ch) * 7.3 + 34
        out.append(f'<rect x="{cx:.1f}" y="180" width="{wch:.1f}" height="24" rx="12" fill="#0c1930" stroke="rgba(96,165,250,0.42)" stroke-width="1"/>')
        out.append(f'<circle cx="{cx + 13:.1f}" cy="192" r="3" fill="{C["sky"]}" style="animation:pulse 2.4s ease-in-out infinite;animation-delay:-{ci * 0.4:.1f}s"/>')
        out.append(f'<text x="{cx + 22:.1f}" y="196.5" font-size="12.5" fill="{C["body"]}">{esc(ch)}</text>')
        cx += wch + 9
    extra = '<clipPath id="av"><circle cx="92" cy="96" r="42"/></clipPath>'
    return star_svg(W, H, "".join(out), extra)


# ---------- card 2: signal (contributions) ----------
def card_signal(d):
    W, H = 880, 310
    out = [bg(W, H, moon=False)]
    out.append(skyline(W, H, 280))
    out.append(f'<text x="34" y="38" fill="{C["sky"]}" font-size="14" font-weight="600" letter-spacing="3">GITHUB SIGNAL</text>')
    out.append(f'<circle cx="716" cy="33.5" r="3.4" fill="{C["green"]}" style="animation:pulse 1.8s ease-in-out infinite"/>')
    out.append(f'<text x="846" y="38" text-anchor="end" fill="{C["dim"]}" font-size="11.5">updated {d["today"].isoformat()}</text>')
    # big total (slot-counter)
    out.append(odometer(34, 92, 46, str(d["total"]), C["ink"]))
    out.append(f'<text x="34" y="118" fill="#7b8aa3" font-size="12.5">contributions · all time</text>')
    out.append(f'<text x="34" y="134" fill="{C["dim"]}" font-size="11.5">{d["last_year"]} in the last 12 months · {d["active"]} active days</text>')
    # streak numbers (slot-counters)
    out.append(odometer(34, 182, 30, str(d["cur"]), C["green"]))
    out.append(f'<text x="34" y="200" fill="#7b8aa3" font-size="12">current streak</text>')
    out.append(odometer(170, 182, 30, str(d["best"]), C["indigo"]))
    out.append(f'<text x="170" y="200" fill="#7b8aa3" font-size="12">longest streak</text>')
    out.append(f'<text x="170" y="216" fill="{C["dim"]}" font-size="11">{fmt_range(d["best_range"])}</text>')
    # heatmap grid: 53 weeks x 7 days, ending this week (Sunday-start)
    days = d["days"]
    today = d["today"]
    end = today + dt.timedelta(days=(6 - today.weekday() + 1) % 7)  # upcoming Saturday
    start = end - dt.timedelta(days=53 * 7 - 1)
    gx, gy, cell, pitch = 318, 78, 8, 10.4
    levels = ["#182642", "#24457e", "#3566c0", "#5f8ff2", "#b6c6ff"]
    out.append(f'<rect x="{gx - 6}" y="{gy - 26}" width="{53 * pitch + 6}" height="{7 * pitch + 30}" rx="10" fill="rgba(6,10,22,0.45)" stroke="rgba(96,165,250,0.16)"/>')
    # month labels
    seen = set()
    for w in range(53):
        day = start + dt.timedelta(days=w * 7)
        lbl_day = day
        if lbl_day.day <= 7 and lbl_day.strftime("%b") not in seen:
            seen.add(lbl_day.strftime("%b"))
            out.append(f'<text x="{gx + w * pitch:.1f}" y="{gy - 8}" font-size="8.5" fill="{C["dim"]}">{lbl_day.strftime("%b")}</text>')
    active_idx = 0
    for w in range(53):
        for wd in range(7):
            day = start + dt.timedelta(days=w * 7 + wd)
            if day > today:
                continue
            n = days.get(day.isoformat(), 0)
            lvl = 0 if n == 0 else 1 if n <= 3 else 2 if n <= 8 else 3 if n <= 15 else 4
            style = ""
            if lvl > 0:
                delay = -((active_idx * 0.085) % 6.5)
                active_idx += 1
                style = f' style="animation:hm 6.5s ease-in-out infinite;animation-delay:{delay:.2f}s"'
            out.append(f'<rect x="{gx + w * pitch:.1f}" y="{gy + wd * pitch:.1f}" width="{cell}" height="{cell}" rx="2" fill="{levels[lvl]}"{style}/>')
    # legend
    lx = gx + 53 * pitch - 4 * 14 - 26
    out.append(f'<text x="{lx - 6}" y="{gy + 7 * pitch + 4}" text-anchor="end" font-size="9" fill="{C["dim"]}">less</text>')
    for i, col in enumerate(levels):
        out.append(f'<rect x="{lx + i * 14}" y="{gy + 7 * pitch - 5}" width="8" height="8" rx="2" fill="{col}"/>')
    out.append(f'<text x="{lx + 4 * 14 + 6}" y="{gy + 7 * pitch + 4}" font-size="9" fill="{C["dim"]}">more</text>')
    # soft sweep across the heatmap box
    out.append('<g clip-path="url(#hbox)"><rect x="300" y="52" width="92" height="104" fill="url(#sw)" style="animation:sweep 5.2s linear infinite"/></g>')
    # divider
    out.append(f'<line x1="34" y1="228" x2="846" y2="228" stroke="rgba(129,140,248,0.2)"/>')
    # mini stats row
    mins = [
        (34, str(len(d["repos"])), "repositories", C["amber"]),
        (240, str(d["profile"]["followers"]), "followers", C["sky"]),
        (430, str(d["stars"]), "stars earned", C["indigo"]),
        (600, f'{d["best_day_n"]} on {dt.date.fromisoformat(d["best_day"]).strftime("%b %d")}', "best day", C["green"]),
    ]
    for x, val, lbl, col in mins:
        out.append(f'<text x="{x}" y="256" fill="{col}" font-size="21" font-weight="700">{esc(val)}</text>')
        out.append(f'<text x="{x}" y="274" fill="#7b8aa3" font-size="11.5">{esc(lbl)}</text>')
    extra = ('<clipPath id="hbox"><rect x="312" y="52" width="557" height="103" rx="10"/></clipPath>'
             '<linearGradient id="sw" x1="0" y1="0" x2="1" y2="0">'
             '<stop offset="0" stop-color="#9ec5ff" stop-opacity="0"/>'
             '<stop offset=".5" stop-color="#9ec5ff" stop-opacity=".16"/>'
             '<stop offset="1" stop-color="#9ec5ff" stop-opacity="0"/></linearGradient>')
    return star_svg(W, H, "".join(out), extra)


# ---------- card 3: languages ----------
LANG_COLORS = {
    "Dart": "#38bdf8", "PHP": "#818cf8", "Go": "#22d3ee", "C++": "#f472b6", "TypeScript": "#60a5fa",
    "HTML": "#fb923c", "CSS": "#a78bfa", "Java": "#fbbf24", "Python": "#34d399", "JavaScript": "#facc15",
    "C": "#94a3b8", "Kotlin": "#c084fc", "Swift": "#fb7185", "Shell": "#86efac", "Ruby": "#f87171",
    "Jupyter Notebook": "#f97316", "GDScript": "#7dd3fc", "Dockerfile": "#38bdf8",
}
FALLBACK = ["#818cf8", "#fbbf24", "#34d399", "#60a5fa", "#f472b6", "#7dd3fc"]


def card_langs(d):
    W, H = 880, 236
    out = [bg(W, H, moon=False)]
    out.append(skyline(W, H, 208))
    out.append(f'<text x="34" y="36" fill="{C["sky"]}" font-size="14" font-weight="600" letter-spacing="3">TOP LANGUAGES</text>')
    out.append(f'<text x="846" y="36" text-anchor="end" fill="{C["dim"]}" font-size="11.5">share of code by repository bytes</text>')
    items = sorted(d["lang_bytes"].items(), key=lambda kv: -kv[1])
    top = items[:5]
    rest = sum(v for _, v in items[5:])
    if rest:
        top.append(("Other", rest))
    total = sum(v for _, v in top) or 1
    y = 64
    for i, (lang, b) in enumerate(top):
        pct = b / total * 100
        col = LANG_COLORS.get(lang, FALLBACK[i % len(FALLBACK)])
        out.append(f'<circle cx="42" cy="{y - 4}" r="4.6" fill="{col}" style="animation:pulse 2.8s ease-in-out infinite;animation-delay:-{i * 0.45:.2f}s"/>')
        out.append(f'<text x="56" y="{y}" fill="{C["body"]}" font-size="13.5" font-weight="600">{esc(lang)}</text>')
        out.append(f'<rect x="196" y="{y - 10}" width="520" height="8" rx="4" fill="#101a30"/>')
        fw = max(6, 520 * pct / 100)
        out.append(f'<g style="transform-origin:196px 0px;animation:bar 5s ease-in-out infinite;animation-delay:-{i * 0.55:.2f}s">')
        out.append(f'<rect x="196" y="{y - 10}" width="{fw:.1f}" height="8" rx="4" fill="{col}"/>')
        out.append(f'<clipPath id="b{i}"><rect x="196" y="{y - 10}" width="{fw:.1f}" height="8" rx="4"/></clipPath>')
        out.append(f'<rect x="196" y="{y - 10}" width="54" height="8" fill="url(#sh)" clip-path="url(#b{i})" '
                   f'style="animation:shine 3.2s linear infinite;animation-delay:-{i * 0.45:.2f}s"/>')
        out.append('</g>')
        out.append(f'<text x="846" y="{y}" text-anchor="end" fill="{C["muted"]}" font-size="12.5">{pct:.0f}%</text>')
        y += 23
    extra = ('<linearGradient id="sh" x1="0" y1="0" x2="1" y2="0">'
             '<stop offset="0" stop-color="#fff" stop-opacity="0"/>'
             '<stop offset=".5" stop-color="#fff" stop-opacity=".38"/>'
             '<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>')
    return star_svg(W, H, "".join(out), extra)


def main():
    os.makedirs(OUT, exist_ok=True)
    d = collect()
    files = {
        "profile.svg": card_profile(d),
        "signal.svg": card_signal(d),
        "langs.svg": card_langs(d),
    }
    for name, svg in files.items():
        with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
            f.write(svg)
    top_lang = sorted(d["lang_bytes"].items(), key=lambda kv: -kv[1])[:3]
    print(f"total={d['total']} last_year={d['last_year']} cur={d['cur']} best={d['best']} "
          f"best_day={d['best_day']}n={d['best_day_n']} active={d['active']} repos={len(d['repos'])} "
          f"stars={d['stars']} langs={top_lang}")
    for name, svg in files.items():
        print(name, len(svg), "bytes")


if __name__ == "__main__":
    main()
