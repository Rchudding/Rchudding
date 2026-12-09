#!/usr/bin/env python3
"""Draws every panel of the Rchudding profile as SVG and writes README.md.

Run locally or from the daily Action. With GITHUB_TOKEN set it pulls live GitHub
numbers; without it, it reuses the last ones saved in assets/stats.json.

One font (Hanken Grotesk, OFL, embedded as a subset), two sizes, two weights.
GitHub shows these 1200-wide images at about 880px, so 22 here reads as ~16px.
"""
from __future__ import annotations

import base64
import hashlib
import io
import json
import os
import random
import urllib.request
from datetime import datetime, timedelta, timezone
from html import escape
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
FONT_FILE = ASSETS / "fonts" / "hanken-grotesk-latin-wght-normal.woff2"
USER = "Rchudding"

# Lives on a laptop, not on GitHub. Update by hand.
TOKENS_APPROVED = "11.5B+"

# The two sizes. Nothing else.
BIG = 56
SMALL = 22

# Palette from the profile picture: night navy and a cold blue backlight.
BG = "#070b16"
SURF = "#0b1222"
SURF2 = "#101a30"
TEXT = "#e8f1ff"
SEC = "#9fb2d1"
MUT = "#6a7ca2"
ACC = "#3fb6ff"
ICE = "#bfe3ff"
AMBER = "#f5b84a"  # Clout's own logo colour

W = 1200
INSET = 12
RADIUS = 24
FAMILY = "'Hanken Grotesk', 'Segoe UI', Helvetica, Arial, sans-serif"
CHARS = "".join(chr(c) for c in range(0x20, 0x7F)) + "·‘’“”✓●›↗…"

_font = TTFont(FONT_FILE)
_cmap = _font.getBestCmap()
_upm = _font["head"].unitsPerEm


def _face() -> str:
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = ["kern", "liga", "calt", "tnum"]
    f = TTFont(FONT_FILE)
    s = subset.Subsetter(opts)
    s.populate(text=CHARS)
    s.subset(f)
    buf = io.BytesIO()
    f.flavor = "woff2"
    f.save(buf)
    b64 = base64.b64encode(buf.getvalue()).decode()
    return (
        "@font-face{font-family:'Hanken Grotesk';font-weight:100 900;"
        f"src:url(data:font/woff2;base64,{b64}) format('woff2')}}"
    )


FACE = _face()


def width(text: str, size: float, weight: int = 400) -> float:
    total = sum(_font["hmtx"][_cmap[ord(c)]][0] if ord(c) in _cmap else _upm * .5 for c in text)
    return total / _upm * size * (1.03 if weight >= 500 else 1)


def wrap(text: str, size: float, max_w: float) -> list[str]:
    lines, cur = [], ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if cur and width(trial, size) > max_w:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    return lines + ([cur] if cur else [])


def fit(text: str, size: float, max_w: float) -> str:
    if width(text, size) <= max_w:
        return text
    while text and width(text + "…", size) > max_w:
        text = text[:-1]
    return text.rstrip() + "…"


def t(x, y, s, size=SMALL, fill=TEXT, weight=400, anchor="start", cls="", extra=""):
    assert size in (BIG, SMALL), size
    c = f' class="{cls}"' if cls else ""
    track = ' letter-spacing="-1.4"' if size == BIG else ""
    return (
        f'<text x="{x:.1f}" y="{y:.1f}"{c} font-family="{FAMILY}" font-size="{size}" '
        f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}"{track}{extra}>{escape(s)}</text>'
    )


CSS = """
text{font-variant-numeric:tabular-nums}
.dot{transform-box:fill-box;transform-origin:center;animation:pulse 2.4s ease-out infinite}
@keyframes pulse{0%{opacity:.55;transform:scale(1)}70%,100%{opacity:0;transform:scale(2.6)}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}.alt{display:none}}
"""


def svg(h: int, body: str, css: str = "", w: int = W, label: str = "") -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        f'role="img" aria-label="{escape(label)}"><style>{FACE}{CSS}{css}</style>{body}</svg>'
    )


def live_dot(cx, cy, r=5):
    return (
        f'<circle class="dot" cx="{cx}" cy="{cy}" r="{r}" fill="{ACC}"/>'
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{ACC}"/>'
    )


def panel(x, y, w, h, fill=SURF, r=RADIUS):
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}"/>'
        f'<rect x="{x + .5}" y="{y + .5}" width="{w - 1}" height="{h - 1}" rx="{r - .5}" '
        f'fill="none" stroke="{TEXT}" stroke-opacity=".08"/>'
    )


def hline(x1, x2, y):
    return f'<line x1="{x1}" y1="{y}" x2="{x2}" y2="{y}" stroke="{TEXT}" stroke-opacity=".08"/>'


# ---------------------------------------------------------------- hero


def hero() -> str:
    H = 500
    x0, y0, w0, h0 = INSET, INSET, W - 2 * INSET, H - 2 * INSET
    rnd = random.Random(7)
    streaks = []
    x = 560
    while x < W:
        sw = rnd.uniform(5, 26)
        top = rnd.uniform(-160, -30)
        op = rnd.uniform(.18, .75) * min(1, (x - 540) / 260)
        g = rnd.choice(["sA", "sB", "sC"])
        streaks.append(f'<rect x="{x:.1f}" y="{top:.1f}" width="{sw:.1f}" height="{H + 200}" fill="url(#{g})" opacity="{op:.2f}"/>')
        x += sw * rnd.uniform(.55, 1.05)
    defs = f"""<defs>
<clipPath id="clip"><rect x="{x0}" y="{y0}" width="{w0}" height="{h0}" rx="{RADIUS}"/></clipPath>
<linearGradient id="sA" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7fd3ff"/><stop offset=".45" stop-color="{ACC}"/><stop offset="1" stop-color="#173f8f" stop-opacity="0"/></linearGradient>
<linearGradient id="sB" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{ACC}"/><stop offset=".6" stop-color="#2367d6"/><stop offset="1" stop-color="#0d2a66" stop-opacity="0"/></linearGradient>
<linearGradient id="sC" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2d7fe0" stop-opacity=".9"/><stop offset=".7" stop-color="#16408f"/><stop offset="1" stop-color="#0a1a3d" stop-opacity="0"/></linearGradient>
<linearGradient id="fadeL" x1="0" y1="0" x2="1" y2="0"><stop offset=".4" stop-color="{BG}"/><stop offset=".64" stop-color="{BG}" stop-opacity="0"/></linearGradient>
<linearGradient id="fadeB" x1="0" y1="0" x2="0" y2="1"><stop offset=".55" stop-color="{BG}" stop-opacity="0"/><stop offset="1" stop-color="{BG}" stop-opacity=".9"/></linearGradient>
<filter id="soft" x="-5%" y="-5%" width="110%" height="110%"><feGaussianBlur stdDeviation="1.4"/></filter>
</defs>"""

    # The manager at work, on a loop.
    lines = [
        ("you", ACC, "make it better", TEXT),
        ("claude", MUT, "reading 14 files", SEC),
        ("claude", MUT, "✓ edited 14 files", SEC),
        ("you", ACC, "sick. ship it", TEXT),
        ("claude", MUT, "✓ pushed to main", SEC),
    ]
    tx, ty, tw = 700, 96, 428
    lh = 44
    th = 52 + lh * (len(lines) + 1) + 12
    cycle = 13.0
    css = "@keyframes cur{0%,49%{opacity:1}50%,100%{opacity:0}}.cur{animation:cur 1s steps(1) infinite}"
    term = [
        f'<rect x="{tx}" y="{ty}" width="{tw}" height="{th}" rx="16" fill="{BG}" fill-opacity=".84"/>',
        f'<rect x="{tx + .5}" y="{ty + .5}" width="{tw - 1}" height="{th - 1}" rx="15.5" fill="none" stroke="{ICE}" stroke-opacity=".16"/>',
    ]
    for i in range(3):
        term.append(f'<circle cx="{tx + 26 + i * 18}" cy="{ty + 26}" r="5" fill="{TEXT}" fill-opacity=".16"/>')
    for i, (who, wc, msg, mc) in enumerate(lines):
        start = (0.8 + i * 1.7) / cycle * 100
        css += (
            f"@keyframes l{i}{{0%,{start:.1f}%{{opacity:0;transform:translateY(4px)}}"
            f"{start + 2.5:.1f}%,88%{{opacity:1;transform:none}}94%,100%{{opacity:0}}}}"
            f".l{i}{{animation:l{i} {cycle}s ease-out infinite}}"
        )
        yy = ty + 52 + 30 + i * lh
        term.append(f'<g class="l{i}">' + t(tx + 26, yy, who, fill=wc, weight=500) + t(tx + 120, yy, msg, fill=mc) + "</g>")
    cy = ty + 52 + 30 + len(lines) * lh
    term.append(t(tx + 26, cy, "you", fill=ACC, weight=500))
    term.append(f'<rect class="cur" x="{tx + 120}" y="{cy - 18}" width="10" height="23" fill="{ICE}"/>')

    lx = 68
    body = [
        defs,
        f'<g clip-path="url(#clip)"><rect width="{W}" height="{H}" fill="{BG}"/>',
        f'<g filter="url(#soft)">{"".join(streaks)}</g>',
        f'<rect width="{W}" height="{H}" fill="url(#fadeL)"/><rect width="{W}" height="{H}" fill="url(#fadeB)"/></g>',
        f'<rect x="{x0 + .5}" y="{y0 + .5}" width="{w0 - 1}" height="{h0 - 1}" rx="{RADIUS - .5}" fill="none" stroke="{TEXT}" stroke-opacity=".08"/>',
        live_dot(lx + 5, 94),
        t(lx + 22, 101, "Rchudding · Claude's manager", fill=SEC),
        t(lx, 192, "I don't write code.", BIG, TEXT, 500),
        t(lx, 256, "I manage the thing", BIG, ICE, 500),
        t(lx, 320, "that does.", BIG, ICE, 500),
        t(lx, 396, "11.5 billion tokens approved since September.", fill=SEC),
        t(lx, 430, "Lines typed by me: zero.", fill=SEC),
        *term,
    ]
    return svg(H, "".join(body), css, label="Rchudding. I don't write code. I manage the thing that does.")


# ---------------------------------------------------------------- cards

CARD_W = 600
CARD_H = 540


def card(side, index, name, desc, visual, foot_l, foot_r, css="", label=""):
    x = INSET if side == "left" else 12
    y = INSET
    w = CARD_W - INSET - 12
    h = CARD_H - 2 * INSET
    px = x + 36
    out = [panel(x, y, w, h)]
    out.append(t(px, y + 60, f"Direct report {index:02d}", fill=MUT))
    out.append(t(px, y + 128, name, BIG, TEXT, 500))
    for i, ln in enumerate(wrap(desc, SMALL, w - 72)[:2]):
        out.append(t(px, y + 178 + i * 32, ln, fill=SEC))
    out.append(visual(px, y + 246, w - 72))
    fy = y + h - 36
    out.append(hline(x, x + w, fy - 42))
    out.append(t(px, fy, foot_l, fill=MUT))
    out.append(t(x + w - 36, fy, foot_r, fill=ACC, anchor="end"))
    return svg(CARD_H, "".join(out), css, w=CARD_W, label=label)


VIS_H = 172


def clout_visual(x, y, w):
    stats = ["237M tokens today", "$124 API value today", "51-day streak"]
    lx = x + 24
    out = [
        f'<rect x="{x}" y="{y}" width="{w}" height="{VIS_H}" rx="16" fill="{SURF2}"/>',
        f'<rect x="{lx}" y="{y + 50}" width="72" height="72" rx="16" fill="{AMBER}"/>',
        f'<path d="M{lx + 46.1} {y + 50 + 24.75}a15.75 15.75 0 1 0 0 22.5" fill="none" stroke="#14110a" stroke-width="7.9" stroke-linecap="round"/>',
        f'<circle cx="{lx + 50.6}" cy="{y + 50 + 36}" r="4" fill="#14110a"/>',
        t(lx + 96, y + 64, "Claude Code · Clout", fill=TEXT, weight=500),
        t(lx + 96, y + 98, "Draining Africa's wells", fill=SEC),
    ]
    for i, s in enumerate(stats):
        out.append(t(lx + 96, y + 132, s, fill=SEC, cls="s0" if i == 0 else f"s{i} alt"))
    return "".join(out)


CLOUT_CSS = (
    "@keyframes flip{0%{opacity:0}4%,30%{opacity:1}34%,100%{opacity:0}}"
    ".s0{animation:flip 9s infinite}.s1{opacity:0;animation:flip 9s -6s infinite}"
    ".s2{opacity:0;animation:flip 9s -3s infinite}"
)


def couch_visual(x, y, w):
    rows = [("mate", ICE, "add tests for login"), ("you", ACC, "approved"), ("claude", MUT, "writing tests…")]
    lx = x + 24
    out = [
        f'<rect x="{x}" y="{y}" width="{w}" height="{VIS_H}" rx="16" fill="{SURF2}"/>',
        t(lx, y + 44, "couch join", fill=MUT) + t(lx + width("couch join ", SMALL), y + 44, "tiger-lamp-42", fill=ACC, weight=500),
    ]
    for i, (who, c, msg) in enumerate(rows):
        yy = y + 88 + i * 34
        out.append(f'<circle cx="{lx + 5}" cy="{yy - 7}" r="5" fill="{c}"/>')
        out.append(t(lx + 22, yy, who, fill=c, weight=500))
        out.append(t(lx + 112, yy, msg, fill=TEXT if who != "claude" else SEC))
    return "".join(out)


# ---------------------------------------------------------------- live stats


def fetch_stats() -> dict:
    cache = ASSETS / "stats.json"
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        since = (datetime.now(timezone.utc) - timedelta(days=30)).strftime("%Y-%m-%dT%H:%M:%SZ")
        q = """query($login:String!,$since:GitTimestamp!){user(login:$login){
          followers{totalCount}
          repositories(first:20, privacy:PUBLIC, ownerAffiliations:OWNER,
                       orderBy:{field:PUSHED_AT, direction:DESC}){totalCount nodes{name
            defaultBranchRef{target{... on Commit{
              recent:history(since:$since){totalCount}
              latest:history(first:8){nodes{messageHeadline committedDate}}}}}}}}}"""
        req = urllib.request.Request(
            "https://api.github.com/graphql",
            data=json.dumps({"query": q, "variables": {"login": USER, "since": since}}).encode(),
            headers={"Authorization": f"bearer {token}", "User-Agent": "profile-gen"},
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                u = json.load(r)["data"]["user"]
            shipped, feed = 0, []
            for repo in u["repositories"]["nodes"]:
                if repo["name"].lower() == USER.lower() or not repo["defaultBranchRef"]:
                    continue
                tgt = repo["defaultBranchRef"]["target"]
                shipped += tgt["recent"]["totalCount"]
                feed += [[c["committedDate"], repo["name"], c["messageHeadline"]] for c in tgt["latest"]["nodes"]]
            feed.sort(reverse=True)
            data = {
                "repos": u["repositories"]["totalCount"],
                "followers": u["followers"]["totalCount"],
                "shipped": shipped,
                "feed": feed[:7],
                "updated": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
            }
            cache.write_text(json.dumps(data))
            return data
        except Exception as e:  # keep the last good numbers
            print("GitHub fetch failed, using cache:", e)
    return json.loads(cache.read_text())


def review(stats: dict) -> str:
    H = 720
    x, y, w, h = INSET, INSET, W - 2 * INSET, H - 2 * INSET
    px = x + 48
    out = [panel(x, y, w, h)]
    out.append(live_dot(px + 5, y + 62))
    out.append(t(px + 22, y + 69, f"Performance review · updated {stats['updated']}", fill=SEC))
    out.append(t(px, y + 140, "Claude, annual review", BIG, TEXT, 500))

    rows = [
        ("Employee", "Claude"),
        ("Manager", "Rchudding"),
        ("Commits shipped, 30 days", f"{stats['shipped']:,}"),
        ("Public repos", f"{stats['repos']:,}"),
        ("Tokens approved", TOKENS_APPROVED),
        ("Lines typed by me", "0"),
        ("Rating", "Exceeds expectations"),
    ]
    col_w = 500
    top = y + 196
    rh = 64
    for i, (k, v) in enumerate(rows):
        out.append(hline(px, px + col_w, top + i * rh))
        yy = top + i * rh + 41
        out.append(t(px, yy, k, fill=SEC))
        out.append(t(px + col_w, yy, v, fill=ACC if k == "Rating" else TEXT, weight=500, anchor="end"))
    out.append(hline(px, px + col_w, top + len(rows) * rh))

    # Right column: live commit feed, then the manager's comment
    hx = 620
    hw = x + w - 48 - hx
    out.append(hline(hx, hx + hw, top))
    out.append(t(hx, top + 41, "Latest from the team", fill=MUT))
    for i, (when, repo, msg) in enumerate(stats["feed"][:4]):
        yy = top + 41 + (i + 1) * 46
        d = datetime.strptime(when[:10], "%Y-%m-%d").strftime("%b %d").replace(" 0", " ")
        out.append(t(hx, yy, repo, fill=ACC, weight=500))
        mx = hx + 96
        out.append(t(mx, yy, fit(msg, SMALL, hw - 96 - 72), fill=TEXT))
        out.append(t(hx + hw, yy, d, fill=MUT, anchor="end"))

    by = top + 41 + 5 * 46 - 4
    bh = top + len(rows) * rh - by
    out.append(panel(hx, by, hw, bh, SURF2, 16))
    out.append(t(hx + 28, by + 48, "Manager's comment", fill=MUT))
    out.append(t(hx + 28, by + 86, "“No idea how any of it works.", fill=ICE, weight=500))
    out.append(t(hx + 28, by + 118, "Keep it.”", fill=ICE, weight=500))
    sx, sy = hx + hw - 104, by + bh - 44
    out.append(
        f'<g transform="rotate(-8 {sx} {sy})"><rect x="{sx - 78}" y="{sy - 26}" width="156" height="46" rx="10" '
        f'fill="none" stroke="{ACC}" stroke-width="2.5" stroke-opacity=".85"/>'
        + t(sx, sy + 5, "APPROVED", fill=ACC, weight=500, anchor="middle", extra=' letter-spacing="2.5"')
        + "</g>"
    )
    return svg(H, "".join(out),
               label=f"Claude's annual review: {stats['shipped']} commits shipped in the last 30 days. Rating: exceeds expectations.")


def footer() -> str:
    H = 196
    out = [
        t(W / 2, 112, "Built by Claude. Approved at 3am.", BIG, ICE, 500, anchor="middle"),
        t(W / 2, 160, "Rchudding · localhost", fill=MUT, anchor="middle"),
    ]
    return svg(H, "".join(out), label="Built by Claude. Approved at 3am.")


# ---------------------------------------------------------------- write


def main():
    stats = fetch_stats()
    files = {
        "hero.svg": hero(),
        "card-clout.svg": card(
            "left", 1, "Clout", "Your Discord status, for your AI coding.",
            clout_visual, "npm i -g cloutcard", "Site ↗", CLOUT_CSS,
            label="Clout: your Discord status, for your AI coding."),
        "card-couch.svg": card(
            "right", 2, "Couch", "Code with Claude together, live.",
            couch_visual, "Peer to peer", "Site ↗",
            label="Couch: code with Claude together, live."),
        "review.svg": review(stats),
        "footer.svg": footer(),
    }
    v = {}
    for name, content in files.items():
        (ASSETS / name).write_text(content, encoding="utf-8")
        v[name] = hashlib.sha1(content.encode()).hexdigest()[:8]

    def img(name, href, w, alt):
        src = f"https://raw.githubusercontent.com/{USER}/{USER}/main/assets/{name}?v={v[name]}"
        return f'<a href="{href}"><img align="top" src="{src}" width="{w}" alt="{escape(alt)}"></a>'

    readme = (
        '<div align="center">'
        + img("hero.svg", f"https://github.com/{USER}", "100%", "Rchudding. I don't write code. I manage the thing that does.")
        + img("card-clout.svg", "https://clout-agx.pages.dev", "50%", "Clout: your Discord status, for your AI coding")
        + img("card-couch.svg", "https://getcouch.pages.dev", "50%", "Couch: code with Claude together, live")
        + img("review.svg", f"https://github.com/{USER}?tab=repositories", "100%", "Claude's annual review, updated daily")
        + img("footer.svg", f"https://github.com/{USER}", "100%", "Built by Claude. Approved at 3am.")
        + "</div>\n"
    )
    (ROOT / "README.md").write_text(readme, encoding="utf-8")
    print("wrote", ", ".join(f"{k} {len(files[k]) // 1024}KB" for k in files))


if __name__ == "__main__":
    main()
