#!/usr/bin/env python3
"""Draws every panel of the Rchudding profile as SVG and writes README.md.

Run locally or from the daily Action. With GITHUB_TOKEN set it pulls live GitHub
numbers; without it, it reuses the last ones saved in assets/stats.json.
Fonts are open-licence (OFL, see assets/fonts) and embedded as subsets.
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
FONTS = ASSETS / "fonts"
USER = "Rchudding"

# Facts that live on a laptop, not on GitHub. Update by hand.
TOKENS_APPROVED = "11.5B+"
TOKENS_SINCE = "since Sep 2026"

# Palette taken from the profile picture: night navy and a cold blue backlight.
BG = "#070b16"
SURF = "#0b1222"
SURF2 = "#0f182c"
LINE = "#1a2642"
TEXT = "#e8f1ff"
SEC = "#9fb2d1"
MUT = "#62749a"
ACC = "#3fb6ff"
ICE = "#bfe3ff"
AMBER = "#f5b84a"  # Clout's own brand colour, only on its logo

W = 1200
INSET = 12
RADIUS = 20

CHARS = "".join(chr(c) for c in range(0x20, 0x7F)) + "·‘’“”✓●›→↗−×…"

FONT_FILES = {
    "sans": "hanken-grotesk-latin-wght-normal.woff2",
    "serif": "instrument-serif-latin-400-italic.woff2",
    "mono": "jetbrains-mono-latin-400-normal.woff2",
}
FAMILY = {"sans": "Hanken Grotesk", "serif": "Instrument Serif", "mono": "JetBrains Mono"}
FALLBACK = {
    "sans": "'Hanken Grotesk', 'Segoe UI', Helvetica, Arial, sans-serif",
    "serif": "'Instrument Serif', Georgia, serif",
    "mono": "'JetBrains Mono', ui-monospace, Consolas, monospace",
}

_font_cache: dict[str, TTFont] = {}
_face_cache: dict[str, str] = {}


def font(kind: str) -> TTFont:
    if kind not in _font_cache:
        _font_cache[kind] = TTFont(FONTS / FONT_FILES[kind])
    return _font_cache[kind]


def face(kind: str) -> str:
    """@font-face rule with a base64 subset of the font."""
    if kind not in _face_cache:
        opts = subset.Options()
        opts.flavor = "woff2"
        opts.layout_features = ["kern", "liga", "calt"]
        f = TTFont(FONTS / FONT_FILES[kind])
        s = subset.Subsetter(opts)
        s.populate(text=CHARS)
        s.subset(f)
        buf = io.BytesIO()
        f.flavor = "woff2"
        f.save(buf)
        b64 = base64.b64encode(buf.getvalue()).decode()
        style = "italic" if kind == "serif" else "normal"
        weight = "100 900" if kind == "sans" else "400"
        _face_cache[kind] = (
            f"@font-face{{font-family:'{FAMILY[kind]}';font-style:{style};font-weight:{weight};"
            f"src:url(data:font/woff2;base64,{b64}) format('woff2')}}"
        )
    return _face_cache[kind]


def width(text: str, kind: str, size: float, tracking: float = 0) -> float:
    f = font(kind)
    cmap = f.getBestCmap()
    hmtx = f["hmtx"]
    upm = f["head"].unitsPerEm
    total = 0
    for ch in text:
        g = cmap.get(ord(ch))
        total += hmtx[g][0] if g else upm * 0.5
    return total / upm * size + tracking * size * max(len(text) - 1, 0)


def wrap(text: str, kind: str, size: float, max_w: float) -> list[str]:
    lines, cur = [], ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if cur and width(trial, kind, size) > max_w:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines


def t(x, y, s, kind="sans", size=16, fill=TEXT, weight=400, anchor="start", cls="", extra=""):
    c = f' class="{cls}"' if cls else ""
    return (
        f'<text x="{x:.1f}" y="{y:.1f}"{c} font-family="{FALLBACK[kind]}" font-size="{size}" '
        f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}"{extra}>{escape(s)}</text>'
    )


BASE_CSS = """
.dot{transform-box:fill-box;transform-origin:center;animation:pulse 2.4s ease-out infinite}
@keyframes pulse{0%{opacity:.55;transform:scale(1)}70%{opacity:0;transform:scale(2.6)}100%{opacity:0;transform:scale(2.6)}}
"""


def svg(h: int, body: str, kinds: list[str], css: str = "", w: int = W, label: str = "") -> str:
    faces = "".join(face(k) for k in kinds)
    reduce = "@media (prefers-reduced-motion:reduce){*{animation:none!important}.alt{display:none}}"
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        f'role="img" aria-label="{escape(label)}"><style>{faces}{BASE_CSS}{css}{reduce}</style>'
        f"{body}</svg>"
    )


def live_dot(cx, cy, r=4):
    return (
        f'<circle class="dot" cx="{cx}" cy="{cy}" r="{r}" fill="{ACC}"/>'
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{ACC}"/>'
    )


def panel(x, y, w, h, fill=SURF):
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{RADIUS}" fill="{fill}"/>'
        f'<rect x="{x + .5}" y="{y + .5}" width="{w - 1}" height="{h - 1}" rx="{RADIUS - .5}" '
        f'fill="none" stroke="{TEXT}" stroke-opacity=".07"/>'
    )


# ---------------------------------------------------------------- hero


def hero() -> str:
    H = 470
    x0, y0, w0, h0 = INSET, INSET, W - 2 * INSET, H - 2 * INSET
    rnd = random.Random(7)

    # The backlight: brushed vertical streaks, like the light behind the silhouette.
    streaks = []
    x = 560
    while x < W:
        sw = rnd.uniform(5, 26)
        top = rnd.uniform(-160, -30)
        op = rnd.uniform(.18, .75) * min(1, (x - 540) / 260)
        grad = rnd.choice(["sA", "sB", "sC"])
        streaks.append(
            f'<rect x="{x:.1f}" y="{top:.1f}" width="{sw:.1f}" height="{H + 200}" fill="url(#{grad})" opacity="{op:.2f}"/>'
        )
        x += sw * rnd.uniform(.55, 1.05)
    defs = f"""<defs>
<clipPath id="clip"><rect x="{x0}" y="{y0}" width="{w0}" height="{h0}" rx="{RADIUS}"/></clipPath>
<linearGradient id="sA" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7fd3ff"/><stop offset=".45" stop-color="{ACC}"/><stop offset="1" stop-color="#173f8f" stop-opacity="0"/></linearGradient>
<linearGradient id="sB" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{ACC}"/><stop offset=".6" stop-color="#2367d6"/><stop offset="1" stop-color="#0d2a66" stop-opacity="0"/></linearGradient>
<linearGradient id="sC" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2d7fe0" stop-opacity=".9"/><stop offset=".7" stop-color="#16408f"/><stop offset="1" stop-color="#0a1a3d" stop-opacity="0"/></linearGradient>
<linearGradient id="fadeL" x1="0" y1="0" x2="1" y2="0"><stop offset=".38" stop-color="{BG}"/><stop offset=".62" stop-color="{BG}" stop-opacity="0"/></linearGradient>
<linearGradient id="fadeB" x1="0" y1="0" x2="0" y2="1"><stop offset=".55" stop-color="{BG}" stop-opacity="0"/><stop offset="1" stop-color="{BG}" stop-opacity=".9"/></linearGradient>
<filter id="soft" x="-5%" y="-5%" width="110%" height="110%"><feGaussianBlur stdDeviation="1.4"/></filter>
</defs>"""

    # Terminal: the manager at work.
    tx, ty, tw = 676, 132, 452
    lines = [
        ("rchudding", ACC, "› ", TEXT, "make it better"),
        ("claude", SEC, "● ", MUT, "reading 14 files"),
        ("claude", SEC, "✓ ", ACC, "edited 14 files  +1,239 −40"),
        ("rchudding", ACC, "› ", TEXT, "sick. ship it"),
        ("claude", SEC, "✓ ", ACC, "pushed to main"),
    ]
    lh = 30
    th = 56 + lh * len(lines) + 24
    cycle = 13.0
    css = ""
    term = [
        f'<rect x="{tx}" y="{ty}" width="{tw}" height="{th}" rx="14" fill="{BG}" fill-opacity=".82"/>',
        f'<rect x="{tx + .5}" y="{ty + .5}" width="{tw - 1}" height="{th - 1}" rx="13.5" fill="none" stroke="{ICE}" stroke-opacity=".16"/>',
        f'<line x1="{tx}" y1="{ty + 40}" x2="{tx + tw}" y2="{ty + 40}" stroke="{ICE}" stroke-opacity=".10"/>',
    ]
    for i in range(3):
        term.append(f'<circle cx="{tx + 22 + i * 16}" cy="{ty + 20}" r="4.5" fill="{TEXT}" fill-opacity=".16"/>')
    term.append(t(tx + tw / 2, ty + 25, "claude · ~/clout", "mono", 12, MUT, anchor="middle"))
    for i, (who, wc, mark, mc, msg) in enumerate(lines):
        start = (0.8 + i * 1.7) / cycle * 100
        css += (
            f"@keyframes l{i}{{0%,{start:.1f}%{{opacity:0;transform:translateY(4px)}}"
            f"{start + 2.5:.1f}%,88%{{opacity:1;transform:none}}94%,100%{{opacity:0}}}}"
            f".l{i}{{animation:l{i} {cycle}s ease-out infinite}}"
        )
        yy = ty + 72 + i * lh
        term.append(
            f'<g class="l{i}">'
            + t(tx + 22, yy, who, "mono", 14, wc)
            + t(tx + 124, yy, mark, "mono", 14, mc)
            + t(tx + 142, yy, msg, "mono", 14, TEXT if who == "rchudding" else SEC)
            + "</g>"
        )
    cy = ty + 72 + len(lines) * lh
    css += (
        f"@keyframes cur{{0%,49%{{opacity:1}}50%,100%{{opacity:0}}}}.cur{{animation:cur 1s steps(1) infinite}}"
    )
    term.append(t(tx + 22, cy, "rchudding", "mono", 14, ACC))
    term.append(t(tx + 124, cy, "›", "mono", 14, TEXT))
    term.append(f'<rect class="cur" x="{tx + 142}" y="{cy - 13}" width="8" height="17" fill="{ICE}"/>')

    lx = 64
    body = [
        defs,
        f'<g clip-path="url(#clip)"><rect x="0" y="0" width="{W}" height="{H}" fill="{BG}"/>',
        f'<g filter="url(#soft)">{"".join(streaks)}</g>',
        f'<rect x="0" y="0" width="{W}" height="{H}" fill="url(#fadeL)"/>',
        f'<rect x="0" y="0" width="{W}" height="{H}" fill="url(#fadeB)"/></g>',
        f'<rect x="{x0 + .5}" y="{y0 + .5}" width="{w0 - 1}" height="{h0 - 1}" rx="{RADIUS - .5}" fill="none" stroke="{TEXT}" stroke-opacity=".07"/>',
        live_dot(lx + 4, 82),
        t(lx + 18, 87, "Rchudding · Claude's manager · on shift", "mono", 14, SEC),
        t(lx, 172, "I don't write code.", "sans", 58, TEXT, 500, extra=' letter-spacing="-1.6"'),
        t(lx, 244, "I manage the thing", "serif", 70, ICE, extra=' letter-spacing="-.5"'),
        t(lx, 308, "that does.", "serif", 70, ICE, extra=' letter-spacing="-.5"'),
        t(lx, 368, "11.5 billion tokens approved since September.", "sans", 18, SEC),
        t(lx, 396, "Lines typed by me: zero.", "sans", 18, SEC),
        *term,
    ]
    return svg(H, "".join(body), ["sans", "serif", "mono"], css,
               label="Rchudding. I don't write code. I manage the thing that does.")


# ---------------------------------------------------------------- cards

CARD_W = 600
CARD_H = 400


def card_frame(side: str):
    # Cards sit side by side at 50% each; keep a 24px gap in the middle.
    x = INSET if side == "left" else 12
    w = CARD_W - INSET - 12
    return x, INSET, w, CARD_H - 2 * INSET


def card(side, index, name, desc, visual, foot_l, foot_r, css="", label=""):
    x, y, w, h = card_frame(side)
    px = x + 32
    out = [panel(x, y, w, h)]
    out.append(t(px, y + 46, f"Direct report {index:02d}", "mono", 13, MUT))
    out.append(t(px, y + 92, name, "sans", 34, TEXT, 500, extra=' letter-spacing="-.8"'))
    for i, ln in enumerate(wrap(desc, "sans", 16, w - 64)):
        out.append(t(px, y + 124 + i * 24, ln, "sans", 16, SEC))
    out.append(visual(px, y + 186, w - 64))
    fy = y + h - 30
    out.append(f'<line x1="{x}" y1="{fy - 26}" x2="{x + w}" y2="{fy - 26}" stroke="{TEXT}" stroke-opacity=".07"/>')
    out.append(t(px, fy, foot_l, "mono", 13, MUT))
    out.append(t(x + w - 32, fy, foot_r, "mono", 13, ACC, anchor="end"))
    return svg(CARD_H, "".join(out), ["sans", "mono"], css, w=CARD_W, label=label)


def clout_visual(x, y, w):
    h = 118
    stats = ["237M tokens today", "$124 API value today", "51-day streak"]
    out = [
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{SURF2}"/>',
        t(x + 20, y + 28, "Using an app", "sans", 12, MUT, 500),
        # Clout's mark, in its own amber
        f'<rect x="{x + 20}" y="{y + 42}" width="56" height="56" rx="12" fill="{AMBER}"/>',
        f'<path d="M{x + 20 + 36} {y + 42 + 19.25}a12.25 12.25 0 1 0 0 17.5" fill="none" stroke="#14110a" stroke-width="6.1" stroke-linecap="round"/>',
        f'<circle cx="{x + 20 + 39.4}" cy="{y + 42 + 28}" r="3.1" fill="#14110a"/>',
        t(x + 92, y + 58, "Claude Code · Clout", "sans", 15, TEXT, 600),
        t(x + 92, y + 80, "Draining Africa's wells", "sans", 14, SEC),
    ]
    for i, s in enumerate(stats):
        cls = "s0" if i == 0 else f"s{i} alt"
        out.append(t(x + 92, y + 100, s, "sans", 14, SEC, cls=cls))
    return "".join(out)


CLOUT_CSS = (
    "@keyframes flip{0%{opacity:0}4%,30%{opacity:1}34%,100%{opacity:0}}"
    ".s0{animation:flip 9s infinite}.s1{opacity:0;animation:flip 9s -6s infinite}"
    ".s2{opacity:0;animation:flip 9s -3s infinite}"
)


def couch_visual(x, y, w):
    h = 118
    rows = [
        ("mate", ICE, "suggests", "add tests for login"),
        ("you", ACC, "approved", "run it"),
        ("claude", SEC, "writing", "login.test.ts…"),
    ]
    out = [
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{SURF2}"/>',
        t(x + 20, y + 28, "$ couch join", "mono", 13, MUT),
        t(x + 20 + width("$ couch join ", "mono", 13), y + 28, "tiger-lamp-42", "mono", 13, ACC),
    ]
    for i, (who, c, verb, msg) in enumerate(rows):
        yy = y + 56 + i * 22
        out.append(f'<circle cx="{x + 24}" cy="{yy - 4.5}" r="3.5" fill="{c}"/>')
        out.append(t(x + 36, yy, who, "mono", 13, c))
        out.append(t(x + 104, yy, verb, "mono", 13, MUT))
        out.append(t(x + 180, yy, msg, "mono", 13, TEXT if who != "claude" else SEC))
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
            for r in u["repositories"]["nodes"]:
                if r["name"].lower() == USER.lower() or not r["defaultBranchRef"]:
                    continue
                tgt = r["defaultBranchRef"]["target"]
                shipped += tgt["recent"]["totalCount"]
                feed += [[c["committedDate"], r["name"], c["messageHeadline"]] for c in tgt["latest"]["nodes"]]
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
    H = 500
    x, y, w, h = INSET, INSET, W - 2 * INSET, H - 2 * INSET
    px = x + 40
    out = [panel(x, y, w, h)]
    out.append(live_dot(px + 4, y + 46))
    out.append(t(px + 18, y + 51, f"Performance review · updated {stats['updated']}", "mono", 13, SEC))
    out.append(t(px, y + 100, "Claude, annual review", "sans", 36, TEXT, 500, extra=' letter-spacing="-.9"'))

    rows = [
        ("Employee", "Claude"),
        ("Manager", "Rchudding"),
        ("Commits shipped, last 30 days", f"{stats['shipped']:,}"),
        ("Public repos", f"{stats['repos']:,}"),
        ("Tokens approved", f"{TOKENS_APPROVED} {TOKENS_SINCE}"),
        ("Lines typed by manager", "0"),
        ("Rating", "Exceeds expectations"),
    ]
    ry = y + 150
    col_w = 500
    for i, (k, v) in enumerate(rows):
        yy = ry + i * 44
        out.append(f'<line x1="{px}" y1="{yy - 28}" x2="{px + col_w}" y2="{yy - 28}" stroke="{TEXT}" stroke-opacity=".07"/>')
        out.append(t(px, yy, k, "sans", 15, SEC))
        is_rating = k == "Rating"
        out.append(t(px + col_w, yy, v, "mono", 15, ACC if is_rating else TEXT, anchor="end"))
    out.append(f'<line x1="{px}" y1="{ry + len(rows) * 44 - 28}" x2="{px + col_w}" y2="{ry + len(rows) * 44 - 28}" stroke="{TEXT}" stroke-opacity=".07"/>')

    # Latest from the team: live commit feed
    hx = 620
    fw = x + w - 40 - hx
    out.append(t(hx, ry - 28 - 18 + 4, "Latest from the team", "sans", 15, SEC))
    fy0 = ry - 28
    for i, (when, repo, msg) in enumerate(stats["feed"][:5]):
        yy = fy0 + 30 + i * 30
        d = datetime.strptime(when[:10], "%Y-%m-%d").strftime("%b %d").replace(" 0", " ")
        out.append(t(hx, yy, d, "mono", 13, MUT))
        out.append(t(hx + 64, yy, repo, "mono", 13, ACC))
        mx = hx + 64 + width(repo + "  ", "mono", 13)
        room = hx + fw - mx
        line = msg
        while width(line, "sans", 14) > room and len(line) > 4:
            line = line[:-2].rstrip() + "…" if not line.endswith("…") else line[:-2].rstrip() + "…"
        out.append(t(mx, yy, line, "sans", 14, TEXT))
    gy = fy0 + 30 + 5 * 30 - 20

    # Manager's comment and the stamp
    cy = gy + 24
    out.append(f'<rect x="{hx}" y="{cy}" width="{x + w - 40 - hx}" height="150" rx="14" fill="{SURF2}"/>')
    out.append(t(hx + 24, cy + 34, "Manager's comment", "sans", 13, MUT, 500))
    out.append(t(hx + 24, cy + 82, "“No idea how any of it works.", "serif", 34, ICE))
    out.append(t(hx + 24, cy + 120, "Keep it.”", "serif", 34, ICE))
    sx, sy = x + w - 40 - 120, cy + 108
    out.append(
        f'<g transform="rotate(-8 {sx} {sy})"><rect x="{sx - 66}" y="{sy - 22}" width="132" height="40" rx="8" fill="none" '
        f'stroke="{ACC}" stroke-width="2" stroke-opacity=".8"/>'
        + t(sx, sy + 5, "APPROVED", "mono", 15, ACC, anchor="middle", extra=' letter-spacing="2" opacity=".9"')
        + "</g>"
    )
    return svg(H, "".join(out), ["sans", "serif", "mono"], label=f"Claude's annual review: {stats['shipped']} commits shipped in the last 30 days. Rating: exceeds expectations.")


def footer() -> str:
    H = 150
    out = [
        t(W / 2, 70, "Built by Claude. Approved at 3am.", "serif", 40, ICE, anchor="middle"),
        t(W / 2, 108, "Rchudding · localhost", "mono", 13, MUT, anchor="middle"),
    ]
    return svg(H, "".join(out), ["serif", "mono"], label="Built by Claude. Approved at 3am.")


# ---------------------------------------------------------------- write


def main():
    stats = fetch_stats()
    files = {
        "hero.svg": hero(),
        "card-clout.svg": card(
            "left", 1, "Clout",
            "Your Discord status, for your AI coding. Tokens, streak and API value, in a voice you pick.",
            clout_visual, "npm i -g cloutcard", "clout-agx.pages.dev ↗", CLOUT_CSS,
            label="Clout: your Discord status, for your AI coding."),
        "card-couch.svg": card(
            "right", 2, "Couch",
            "Share a live Claude Code session with a join code. Your mates suggest, you approve.",
            couch_visual, "peer to peer · no accounts", "getcouch.pages.dev ↗",
            label="Couch: share a live Claude Code session with a join code."),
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
        + img("card-couch.svg", "https://getcouch.pages.dev", "50%", "Couch: share a live Claude Code session with a join code")
        + img("review.svg", f"https://github.com/{USER}?tab=repositories", "100%", "Claude's annual review, updated daily")
        + img("footer.svg", f"https://github.com/{USER}", "100%", "Built by Claude. Approved at 3am.")
        + "</div>\n"
    )
    (ROOT / "README.md").write_text(readme, encoding="utf-8")
    print("wrote", ", ".join(f"{k} {len(files[k]) // 1024}KB" for k in files))


if __name__ == "__main__":
    main()
