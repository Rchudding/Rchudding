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

# Discord's own dark popout colours, so the card reads as the real thing.
D_CARD = "#111214"
D_TEXT = "#f2f3f5"
D_SEC = "#b5bac1"


def clout_card(x, y):
    """The Clout card as Discord shows it. Its stat line flips, like the real one."""
    w, h = 496, 236
    ix, iy, s = x + 28, y + 72, 96
    k = s / 64
    stats = ["237M tokens today", "$124 API value today", "51-day streak"]
    out = [
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16" fill="{D_CARD}"/>',
        f'<rect x="{x + .5}" y="{y + .5}" width="{w - 1}" height="{h - 1}" rx="15.5" fill="none" stroke="#ffffff" stroke-opacity=".06"/>',
        t(x + 28, y + 48, "Using an app", fill=D_SEC, weight=500),
        f'<rect x="{ix}" y="{iy}" width="{s}" height="{s}" rx="20" fill="{AMBER}"/>',
        f'<path d="M{ix + 41 * k:.1f} {iy + 22 * k:.1f}a{14 * k:.2f} {14 * k:.2f} 0 1 0 0 {20 * k:.2f}" fill="none" '
        f'stroke="#14110a" stroke-width="{7 * k:.1f}" stroke-linecap="round"/>',
        f'<circle cx="{ix + 45 * k:.1f}" cy="{iy + 32 * k:.1f}" r="{3.5 * k:.1f}" fill="#14110a"/>',
        t(x + 148, y + 96, "Claude Code", fill=D_TEXT, weight=500),
        t(x + 148, y + 130, "Draining Africa's wells", fill=D_SEC),
        t(x + 148, y + 198, "2:48:11 elapsed", fill=D_SEC),
    ]
    for i, st in enumerate(stats):
        out.append(t(x + 148, y + 164, st, fill=D_SEC, cls="s0" if i == 0 else f"s{i} alt"))
    return "".join(out)


FLIP_CSS = (
    "@keyframes flip{0%{opacity:0}3%,30%{opacity:1}33%,100%{opacity:0}}"
    ".s0{animation:flip 12s ease-out infinite}.s1{opacity:0;animation:flip 12s ease-out -8s infinite}"
    ".s2{opacity:0;animation:flip 12s ease-out -4s infinite}"
)


def hero() -> str:
    H = 456
    x, y, w, h = INSET, INSET, W - 2 * INSET, H - 2 * INSET
    lx = 64
    out = [panel(x, y, w, h)]
    out.append(t(lx, 180, "Rchudding", BIG, TEXT, 500))
    for i, ln in enumerate(["I build tools for people who code with Claude.", "Everything here was written with Claude Code."]):
        out.append(t(lx, 236 + i * 34, ln, fill=SEC))
    out.append(t(lx, 344, "11.5B tokens since September, counted by Clout", fill=MUT))
    out.append(clout_card(640, 110))
    return svg(H, "".join(out), FLIP_CSS,
               label="Rchudding. I build tools for people who code with Claude.")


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


def work(stats: dict) -> str:
    H = 400
    x, y, w, h = INSET, INSET, W - 2 * INSET, H - 2 * INSET
    lx, rx = 64, 600
    out = [panel(x, y, w, h)]
    out.append(f'<line x1="{rx - 40}" y1="{y + 40}" x2="{rx - 40}" y2="{y + h - 40}" stroke="{TEXT}" stroke-opacity=".08"/>')

    out.append(t(lx, y + 64, "Projects", fill=MUT))
    projects = [
        ("Clout", "Your Discord status for your AI coding", "clout-agx.pages.dev"),
        ("Couch", "Code with Claude together, live", "getcouch.pages.dev"),
    ]
    for i, (name, desc, url) in enumerate(projects):
        py = y + 128 + i * 128
        out.append(t(lx, py, name, fill=TEXT, weight=500))
        out.append(t(lx, py + 34, desc, fill=SEC))
        out.append(t(lx, py + 68, url, fill=ACC))

    out.append(t(rx, y + 64, "Recent commits", fill=MUT))
    cw = x + w - 64 - rx
    for i, (when, repo, msg) in enumerate(stats["feed"][:6]):
        ry = y + 128 + i * 44
        d = datetime.strptime(when[:10], "%Y-%m-%d").strftime("%b %d").replace(" 0", " ")
        out.append(t(rx, ry, d, fill=MUT))
        out.append(t(rx + 88, ry, repo, fill=TEXT, weight=500))
        out.append(t(rx + 168, ry, fit(msg, SMALL, cw - 168), fill=SEC))
    return svg(H, "".join(out), label="Projects: Clout and Couch. Recent commits.")


# ---------------------------------------------------------------- write


def main():
    stats = fetch_stats()
    files = {"hero.svg": hero(), "work.svg": work(stats)}
    v = {}
    for name, content in files.items():
        (ASSETS / name).write_text(content, encoding="utf-8")
        v[name] = hashlib.sha1(content.encode()).hexdigest()[:8]
    for old in ("card-clout.svg", "card-couch.svg", "review.svg", "footer.svg"):
        (ASSETS / old).unlink(missing_ok=True)

    def img(name, alt):
        src = f"https://raw.githubusercontent.com/{USER}/{USER}/main/assets/{name}?v={v[name]}"
        return f'<img src="{src}" width="100%" alt="{escape(alt)}">'

    nl = chr(10)
    readme = nl.join([
        '<div align="center">', "",
        img("hero.svg", "Rchudding. I build tools for people who code with Claude."), "",
        img("work.svg", "Projects: Clout and Couch. Recent commits."), "",
        '<a href="https://clout-agx.pages.dev">Clout</a> &nbsp;·&nbsp; <a href="https://getcouch.pages.dev">Couch</a>', "",
        "</div>", "",
    ])
    (ROOT / "README.md").write_text(readme, encoding="utf-8")
    print("wrote", ", ".join(f"{k} {len(files[k]) // 1024}KB" for k in files))


if __name__ == "__main__":
    main()
