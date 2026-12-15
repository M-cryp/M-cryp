"""Generate animated square-based SVG cards for a GitHub profile README.

Usage:
    python scripts/generate.py            # uses GITHUB_TOKEN if set, else demo data
Reads config.json, writes assets/dark/*.svg and assets/light/*.svg
"""
import datetime as dt
import hashlib
import json
import os
import urllib.request
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
ACCENT = CFG.get("accent", "#e5242d")
W = 840
FONT = "ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace"

THEMES = {
    "dark": {"bg": "#0d1117", "fg": "#e6edf3", "dim": "#7d8590", "card": "#161b22",
             "line": "#30363d", "empty": "#21262d"},
    "light": {"bg": "#ffffff", "fg": "#1f2328", "dim": "#656d76", "card": "#f6f8fa",
              "line": "#d0d7de", "empty": "#ebedf0"},
}

# 5x7 pixel font
GLYPHS = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01111", "10000", "10000", "10000", "10000", "10000", "01111"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01111", "10000", "10000", "10011", "10001", "10001", "01111"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
    "J": ["00111", "00010", "00010", "00010", "00010", "10010", "01100"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "Q": ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    " ": ["000"] * 7,
}


def shade(hex_color, f):
    """f<1 darkens, f>1 lightens toward white."""
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    if f <= 1:
        r, g, b = (int(c * f) for c in (r, g, b))
    else:
        t = f - 1
        r, g, b = (int(c + (255 - c) * t) for c in (r, g, b))
    return f"#{r:02x}{g:02x}{b:02x}"


def svg(h, body, t, extra_css=""):
    css = f"""
    .t{{font-family:{FONT};fill:{t['fg']}}} .d{{font-family:{FONT};fill:{t['dim']}}}
    .a{{fill:{ACCENT}}}
    .pop{{opacity:0;transform-box:fill-box;transform-origin:center;animation:pop .45s cubic-bezier(.2,1.4,.4,1) forwards}}
    .fade{{opacity:0;animation:fade .6s ease forwards}}
    .grow{{transform-box:fill-box;transform-origin:bottom;transform:scaleY(0);animation:grow .5s ease-out forwards}}
    @keyframes pop{{0%{{opacity:0;transform:scale(.2)}}100%{{opacity:1;transform:scale(1)}}}}
    @keyframes fade{{to{{opacity:1}}}}
    @keyframes grow{{to{{transform:scaleY(1)}}}}
    {extra_css}"""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h}" viewBox="0 0 {W} {h}">'
            f"<style>{css}</style>"
            f'<rect width="{W}" height="{h}" rx="12" fill="{t["bg"]}" stroke="{t["line"]}"/>'
            f"{body}</svg>")


def title(x, y, label, cmd, t, delay=0):
    return (f'<g class="fade" style="animation-delay:{delay}s">'
            f'<rect x="{x}" y="{y - 11}" width="11" height="11" class="a"/>'
            f'<text x="{x + 20}" y="{y}" class="t" font-size="16" font-weight="700">{escape(label)}</text>'
            f'<text x="{x + 30 + len(label) * 10}" y="{y}" class="d" font-size="13">{escape(cmd)}</text></g>')


# ---------------------------------------------------------------- cards
def card_header(t):
    name = CFG["name"].upper()
    px, gap = 13, 3
    cols = sum(len(GLYPHS.get(c, GLYPHS[" "])[0]) + 1 for c in name)
    x0 = (W - cols * (px + gap)) // 2
    y0 = 40
    body, x, i = [], x0, 0
    for ch in name:
        g = GLYPHS.get(ch, GLYPHS[" "])
        for r, row in enumerate(g):
            for c, bit in enumerate(row):
                if bit == "1":
                    d = 0.02 * i + 0.03 * r
                    col = shade(ACCENT, 0.75 + 0.05 * ((r + c) % 3))
                    body.append(f'<rect class="pop" style="animation-delay:{d:.2f}s" x="{x + c * (px + gap)}" '
                                f'y="{y0 + r * (px + gap)}" width="{px}" height="{px}" rx="2" fill="{col}"/>')
                    i += 1
        x += (len(g[0]) + 1) * (px + gap)
    # scattered decorative squares
    import random
    rnd = random.Random(7)
    for k in range(70):
        sx = rnd.choice([rnd.randrange(20, 250), rnd.randrange(W - 250, W - 30)])
        sy = rnd.randrange(14, 140)
        op = rnd.choice([.25, .45, .7])
        body.append(f'<rect x="{sx}" y="{sy}" width="8" height="8" fill="{ACCENT}" opacity="0">'
                    f'<animate attributeName="opacity" values="0;{op};0" dur="{rnd.uniform(2, 5):.1f}s" '
                    f'begin="{rnd.uniform(0, 3):.1f}s" repeatCount="indefinite"/></rect>')
    ty = y0 + 7 * (px + gap) + 34
    body.append(f'<text class="d fade" style="animation-delay:1.4s" x="{W // 2}" y="{ty}" font-size="15" '
                f'text-anchor="middle">{escape(CFG["tagline"])}  ·  {escape(CFG["location"])}</text>')
    return svg(200, "".join(body), t)


def card_about(t):
    rows = CFG["about"]
    h = 70 + len(rows) * 34
    b = [title(28, 40, "about", "git log --graph", t)]
    x = 44
    b.append(f'<line x1="{x}" y1="70" x2="{x}" y2="{70 + (len(rows) - 1) * 34}" stroke="{ACCENT}" stroke-width="3" '
             f'stroke-dasharray="1000" stroke-dashoffset="1000"><animate attributeName="stroke-dashoffset" to="0" '
             f'dur="1.2s" begin=".3s" fill="freeze"/></line>')
    for i, (ref, msg, when) in enumerate(rows):
        y = 70 + i * 34
        d = 0.35 + i * 0.18
        hsh = hashlib.sha1(msg.encode()).hexdigest()[:7]
        b.append(f'<rect class="pop" style="animation-delay:{d:.2f}s" x="{x - 7}" y="{y - 7}" width="14" height="14" '
                 f'rx="2" fill="{ACCENT if i else t["bg"]}" stroke="{ACCENT}" stroke-width="3"/>')
        g = f'<g class="fade" style="animation-delay:{d + .1:.2f}s">'
        g += f'<text x="{x + 24}" y="{y + 5}" class="d" font-size="13">{hsh}</text>'
        tx = x + 92
        if ref:
            g += f'<text x="{tx}" y="{y + 5}" font-family="{FONT}" font-size="13" fill="{ACCENT}">({escape(ref)})</text>'
            tx += (len(ref) + 3) * 8
        g += f'<text x="{tx}" y="{y + 5}" class="t" font-size="13">{escape(msg)}</text>'
        g += f'<text x="{W - 28}" y="{y + 5}" class="d" font-size="12" text-anchor="end">{escape(when)}</text></g>'
        b.append(g)
    return svg(h, "".join(b), t)


def card_stack(t):
    items = CFG["stack"]
    per = 6
    cw, ch = (W - 56) // per, 74
    rows = (len(items) + per - 1) // per
    h = 70 + rows * (ch + 12) + 6
    b = [title(28, 40, "stack", f"ls ~/stack | wc -l  {len(items)}", t)]
    for i, (name, col) in enumerate(items):
        cx, cy = 28 + (i % per) * cw, 60 + (i // per) * (ch + 12)
        d = 0.2 + i * 0.07
        abbr = {"JavaScript": "JS", "VS Code": "VS"}.get(name, name[:2].upper())
        b.append(f'<g class="pop" style="animation-delay:{d:.2f}s">'
                 f'<rect x="{cx + 4}" y="{cy}" width="{cw - 8}" height="{ch}" rx="8" fill="{t["card"]}" stroke="{t["line"]}"/>'
                 f'<rect x="{cx + cw / 2 - 16}" y="{cy + 10}" width="32" height="32" rx="5" fill="{col}"/>'
                 f'<text x="{cx + cw / 2}" y="{cy + 31}" font-family="{FONT}" font-size="13" font-weight="700" '
                 f'fill="#fff" text-anchor="middle">{escape(abbr)}</text>'
                 f'<text x="{cx + cw / 2}" y="{cy + 62}" class="t" font-size="12" text-anchor="middle">{escape(name)}</text></g>')
    return svg(h, "".join(b), t)


def card_stats(t, s):
    vals = [("commits", s["commits"]), ("PRs", s["prs"]), ("issues", s["issues"]),
            ("stars", s["stars"]), ("repos", s["repos"])]
    h = 330
    b = [title(28, 40, "stats", "gh api graphql", t)]
    # bars (left half)
    mx = max(v for _, v in vals) or 1
    bw, base, maxblocks, bh = 58, 280, 12, 14
    for i, (lab, v) in enumerate(vals):
        x = 40 + i * 78
        n = max(1, round((v / mx) ** 0.5 * maxblocks)) if v else 0
        for k in range(n):
            d = 0.2 + i * 0.12 + k * 0.05
            col = shade(ACCENT, 0.55 + 0.45 * (k / max(1, maxblocks - 1)) + (0.25 if k == n - 1 else 0))
            b.append(f'<rect class="pop" style="animation-delay:{d:.2f}s" x="{x}" y="{base - (k + 1) * (bh + 2)}" '
                     f'width="{bw}" height="{bh}" rx="2" fill="{col}"/>')
        top = base - n * (bh + 2) - 10
        b.append(f'<text class="t fade" style="animation-delay:{0.3 + i * .12 + n * .05:.2f}s" x="{x + bw / 2}" y="{top}" '
                 f'font-size="15" font-weight="700" text-anchor="middle">{v:,}</text>')
        b.append(f'<text class="d" x="{x + bw / 2}" y="{base + 22}" font-size="12" text-anchor="middle">{lab}</text>')
    # languages waffle (right half)
    langs = s["languages"][:5]
    total = sum(v for _, v, _ in langs) or 1
    b.append(title(450, 40, "languages", "", t, .2))
    cells, palette = [], [shade(ACCENT, f) for f in (1.0, 1.75, 0.7, 1.4, 0.45)]
    for li, (ln, v, _) in enumerate(langs):
        cells += [li] * round(v / total * 100)
    cells = (cells + [len(langs) - 1] * 100)[:100]
    for k, li in enumerate(cells):
        r, c = divmod(k, 10)
        d = 0.3 + (r + c) * 0.04
        b.append(f'<rect class="pop" style="animation-delay:{d:.2f}s" x="{450 + c * 20}" y="{70 + r * 20}" '
                 f'width="17" height="17" rx="2" fill="{palette[li]}"/>')
    for li, (ln, v, _) in enumerate(langs):
        y = 84 + li * 26
        b.append(f'<g class="fade" style="animation-delay:{0.8 + li * .1:.2f}s"><rect x="670" y="{y - 10}" width="11" '
                 f'height="11" fill="{palette[li]}"/><text x="690" y="{y}" class="t" font-size="12">{escape(ln)}</text>'
                 f'<text x="{W - 28}" y="{y}" class="d" font-size="12" text-anchor="end">{v / total * 100:.1f}%</text></g>')
    return svg(h, "".join(b), t)


def card_streak(t, s):
    days = s["days"][-7 * 30:]
    h = 264
    b = [title(28, 40, "streak", f"current {s['current']} days · longest {s['longest']} days", t)]
    mx = max((c for _, c in days), default=1) or 1
    sz = 19
    weeks = (len(days) + 6) // 7
    x0 = (W - weeks * (sz + 3)) // 2
    for i, (_, c) in enumerate(days):
        col_i, row = divmod(i, 7)
        if c == 0:
            fill = t["empty"]
        else:
            fill = shade(ACCENT, 0.45 + 0.55 * min(1, c / (mx * 0.6)))
        d = 0.1 + col_i * 0.035 + row * 0.015
        b.append(f'<rect class="pop" style="animation-delay:{d:.2f}s" x="{x0 + col_i * (sz + 3)}" y="{66 + row * (sz + 3)}" '
                 f'width="{sz}" height="{sz}" rx="3" fill="{fill}"/>')
    b.append(f'<text class="d" x="{W - 28}" y="{h - 16}" font-size="12" text-anchor="end">'
             f'{s["year_total"]:,} contributions in the last year</text>')
    return svg(h, "".join(b), t)


def card_projects(t):
    ps = CFG["projects"]
    cw, ch = (W - 70) // 2, 120
    rows = (len(ps) + 1) // 2
    h = 70 + rows * (ch + 16)
    b = [title(28, 40, "projects", "gh repo list --pinned", t)]
    for i, (name, desc, tags) in enumerate(ps):
        x, y = 28 + (i % 2) * (cw + 14), 62 + (i // 2) * (ch + 16)
        d = 0.2 + i * 0.15
        g = f'<g class="fade" style="animation-delay:{d:.2f}s">'
        g += f'<rect x="{x}" y="{y}" width="{cw}" height="{ch}" rx="8" fill="{t["card"]}" stroke="{t["line"]}"/>'
        g += f'<text x="{x + 18}" y="{y + 30}" font-family="{FONT}" font-size="15" font-weight="700" fill="{ACCENT}">{escape(name)}</text>'
        for k in range(3):
            g += (f'<rect x="{x + cw - 50 + k * 11}" y="{y + 18}" width="8" height="8" fill="{ACCENT}" opacity="0">'
                  f'<animate attributeName="opacity" values="0;1;0" dur="1.5s" begin="{k * .25:.2f}s" repeatCount="indefinite"/></rect>')
        # wrap desc
        words, line, lines = desc.split(), "", []
        for w in words:
            if len(line) + len(w) > 46:
                lines.append(line)
                line = ""
            line += w + " "
        lines.append(line)
        for li, ln in enumerate(lines[:2]):
            g += f'<text x="{x + 18}" y="{y + 56 + li * 18}" class="d" font-size="12">{escape(ln.strip())}</text>'
        tx = x + 18
        for tg in tags:
            g += f'<rect x="{tx}" y="{y + ch - 26}" width="9" height="9" rx="2" fill="{ACCENT}"/>'
            g += f'<text x="{tx + 14}" y="{y + ch - 17}" class="t" font-size="11">{escape(tg)}</text>'
            tx += 30 + len(tg) * 7
        b.append(g + "</g>")
    return svg(h, "".join(b), t)


def card_push(t):
    h = 110
    n = 52
    b = [f'<text x="28" y="40" font-family="{FONT}" font-size="15" font-weight="700" fill="{ACCENT}">$</text>',
         f'<text x="44" y="40" class="t" font-size="15" font-weight="700">git push origin main</text>']
    for i in range(n):
        d = 0.3 + i * 0.05
        b.append(f'<rect class="pop" style="animation-delay:{d:.2f}s" x="{28 + i * 15}" y="58" width="12" height="12" '
                 f'rx="2" fill="{shade(ACCENT, 0.6 + 0.4 * i / n)}"/>')
    b.append(f'<text class="d fade" style="animation-delay:{0.3 + n * .05:.2f}s" x="28" y="92" font-size="12">'
             f'Writing objects: 100% (2,400/2,400), done.  Everything up-to-date</text>')
    return svg(h, "".join(b), t)


# ---------------------------------------------------------------- data
def gql(query, variables, token):
    req = urllib.request.Request("https://api.github.com/graphql",
                                 data=json.dumps({"query": query, "variables": variables}).encode(),
                                 headers={"Authorization": f"bearer {token}", "User-Agent": "github-squares"})
    with urllib.request.urlopen(req, timeout=30) as r:
        out = json.loads(r.read())
    if "errors" in out:
        raise RuntimeError(out["errors"])
    return out["data"]


QUERY = """query($login:String!){user(login:$login){
  contributionsCollection{totalCommitContributions restrictedContributionsCount
    contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}
  pullRequests{totalCount} issues{totalCount}
  repositories(ownerAffiliations:OWNER,isFork:false,first:100){totalCount nodes{stargazerCount
    languages(first:10,orderBy:{field:SIZE,direction:DESC}){edges{size node{name color}}}}}}}"""


def streaks(days):
    cur = 0
    seq = list(days)
    if seq and seq[-1][1] == 0:  # today not counted yet
        seq = seq[:-1]
    for _, c in reversed(seq):
        if c == 0:
            break
        cur += 1
    longest = run = 0
    for _, c in days:
        run = run + 1 if c else 0
        longest = max(longest, run)
    return cur, longest


def fetch_stats():
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token or CFG["username"].startswith("YOUR_"):
        print("No token/username -> demo data")
        import random
        rnd = random.Random(3)
        today = dt.date.today()
        days = [((today - dt.timedelta(days=i)).isoformat(), rnd.choice([0, 0, 1, 2, 3, 5, 8]))
                for i in range(364, -1, -1)]
        cur, lon = streaks(days)
        return {"commits": 640, "prs": 21, "issues": 9, "stars": 37, "repos": 14, "days": days,
                "current": cur, "longest": lon, "year_total": sum(c for _, c in days),
                "languages": [("C++", 46, ""), ("Python", 28, ""), ("SQL", 12, ""), ("Shell", 8, ""), ("HTML", 6, "")]}
    u = gql(QUERY, {"login": CFG["username"]}, token)["user"]
    cc = u["contributionsCollection"]
    days = [(d["date"], d["contributionCount"]) for w in cc["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
    langs = {}
    for repo in u["repositories"]["nodes"]:
        for e in repo["languages"]["edges"]:
            langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
    top = sorted(langs.items(), key=lambda kv: -kv[1])[:5]
    cur, lon = streaks(days)
    return {"commits": cc["totalCommitContributions"] + cc["restrictedContributionsCount"],
            "prs": u["pullRequests"]["totalCount"], "issues": u["issues"]["totalCount"],
            "stars": sum(r["stargazerCount"] for r in u["repositories"]["nodes"]),
            "repos": u["repositories"]["totalCount"], "days": days, "current": cur, "longest": lon,
            "year_total": cc["contributionCalendar"]["totalContributions"],
            "languages": [(n, v, "") for n, v in top] or [("None yet", 1, "")]}


def main():
    s = fetch_stats()
    for mode, t in THEMES.items():
        out = ROOT / "assets" / mode
        out.mkdir(parents=True, exist_ok=True)
        cards = {"header": card_header(t), "about": card_about(t), "stack": card_stack(t),
                 "stats": card_stats(t, s), "streak": card_streak(t, s), "projects": card_projects(t),
                 "push": card_push(t)}
        for k, v in cards.items():
            (out / f"{k}.svg").write_text(v, encoding="utf-8")
    print("done")


if __name__ == "__main__":
    main()
