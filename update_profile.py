"""Render dark_mode.svg / light_mode.svg: neofetch-style profile card with live GitHub stats.

Run daily by .github/workflows/update_profile.yml. Stdlib only.
To change the picture, replace ascii-art.txt (any plain-text art, ~64 cols x 38 rows).
"""
import datetime
import json
import os
import re
import urllib.request
from html import escape

USER = "Ronaltama"
WIDTH = 60  # characters per info line, dots fill the gap between key and value

INFO = [
    ("OS", "Linux (CachyOS), Windows 11"),
    ("Uptime", None),  # filled from account creation date
    ("Host", "Freelance"),
    ("Location", "Surakarta, Indonesia"),
    ("Role", "Software Engineer"),
    None,
    ("Languages.Programming", "PHP, Go, JavaScript, TypeScript"),
    ("Languages.Mobile", "Dart (Flutter)"),
    ("Languages.Embedded", "C/C++ (Arduino)"),
    ("Languages.Real", "Indonesian, English"),
    None,
    ("Frameworks", "Laravel, Vue, Next.js, Flutter"),
    ("Interests", "System Architecture, IoT, Automation"),
    None,
    "Contact",
    ("GitHub", USER),
    ("LinkedIn", "ronaltama"),
    ("Instagram", "ronaltama"),
    ("Website", "ronaltama.my.id"),
    None,
    "GitHub Stats",
]

PALETTES = {
    "dark_mode.svg": dict(bg="#161b22", text="#c9d1d9", key="#ffa657", value="#a5d6ff", dots="#616e7f", art="#c9d1d9"),
    "light_mode.svg": dict(bg="#f6f8fa", text="#24292f", key="#953800", value="#0a3069", dots="#c2cfde", art="#24292f"),
}


def get(url):
    headers = {"User-Agent": "profile-card-updater", "Accept": "application/vnd.github+json"}
    if os.getenv("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
        return json.load(r)


def parse_contributions(html):
    m = re.search(r"([\d,]+)\s+contributions?\s+in the last year", html)
    if not m:
        raise ValueError("contribution count not found on GitHub calendar page")
    return int(m.group(1).replace(",", ""))


def fetch_contributions():
    # shortcut: scrapes the public calendar HTML (same number visitors see, no personal token); switch to GraphQL if GitHub changes the markup.
    req = urllib.request.Request(f"https://github.com/users/{USER}/contributions", headers={"User-Agent": "profile-card-updater"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return parse_contributions(r.read().decode())


def fetch_stats():
    # No fallback numbers on purpose: if the API fails the job fails and the old SVGs stay.
    user = get(f"https://api.github.com/users/{USER}")
    stars, own, page = 0, 0, 1
    while True:
        repos = get(f"https://api.github.com/users/{USER}/repos?per_page=100&page={page}")
        mine = [r for r in repos if not r["fork"]]
        own += len(mine)
        stars += sum(r["stargazers_count"] for r in mine)
        if len(repos) < 100:
            break
        page += 1
    created = datetime.date.fromisoformat(user["created_at"][:10])
    return dict(created=created, repos=own, followers=user["followers"], stars=stars, contributions=fetch_contributions())


def add_months(d, n):
    y, m = divmod(d.month - 1 + n, 12)
    first_next = datetime.date(d.year + y + (m + 1) // 12, (m + 1) % 12 + 1, 1)
    return d.replace(year=d.year + y, month=m + 1, day=min(d.day, (first_next - datetime.timedelta(days=1)).day))


def uptime(since, today):
    months = (today.year - since.year) * 12 + today.month - since.month
    if add_months(since, months) > today:
        months -= 1
    days = (today - add_months(since, months)).days
    parts = [(months // 12, "year"), (months % 12, "month"), (days, "day")]
    return ", ".join(f"{n} {u}{'s' if n != 1 else ''}" for n, u in parts if n) or "0 days"


def kv(key, value, width=WIDTH):
    """One '. key: ..... value' line as SVG tspans."""
    keys = '</tspan>.<tspan class="key">'.join(escape(k) for k in key.split("."))
    dots = "." * max(1, width - len(key) - len(str(value)) - 4)
    return (f'<tspan class="dots">. </tspan><tspan class="key">{keys}</tspan>:'
            f'<tspan class="dots"> {dots} </tspan><tspan class="value">{escape(str(value))}</tspan>')


def render(art, stats, colors, today):
    lines = [f'{USER.lower()}@github <tspan class="dots">{"-" * (WIDTH - len(USER) - 8)}</tspan>']
    for item in INFO:
        if item is None:
            lines.append("")
        elif isinstance(item, str):
            lines.append(f'- {item} <tspan class="dots">{"-" * (WIDTH - len(item) - 3)}</tspan>')
        else:
            key, value = item
            lines.append(kv(key, value if value is not None else uptime(stats["created"], today)))
    half = (WIDTH - 3) // 2  # " | " separator takes 3 chars
    lines.append(kv("Repos", stats["repos"], half) + " | " + kv("Stars", stats["stars"], half))
    lines.append(kv("Contribs (1y)", f"{stats['contributions']:,}", half) + " | " + kv("Followers", stats["followers"], half))

    art_lh, info_lh, pad = 14, 21.5, 30
    height = round(max(len(art) * art_lh, len(lines) * info_lh) + pad * 2)
    art_svg = "\n".join(f'<tspan x="{pad}" y="{pad + 10 + i * art_lh}">{escape(l)}</tspan>' for i, l in enumerate(art))
    info_svg = "\n".join(f'<tspan x="445" y="{pad + 14 + i * info_lh:.1f}">{l or " "}</tspan>' for i, l in enumerate(lines))
    c = colors
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" font-family="ConsolasFallback,Consolas,'Courier New',monospace" width="985" height="{height}" font-size="14px">
<style>
.key {{fill: {c["key"]};}} .value {{fill: {c["value"]};}} .dots {{fill: {c["dots"]};}}
text, tspan {{white-space: pre;}}
</style>
<rect width="985" height="{height}" fill="{c["bg"]}" rx="15"/>
<text fill="{c["art"]}" font-size="10.5px" xml:space="preserve">
{art_svg}
</text>
<text fill="{c["text"]}" xml:space="preserve">
{info_svg}
</text>
</svg>
'''


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "ascii-art.txt"), encoding="utf-8") as f:
        art = [l.rstrip() for l in f.read().splitlines()]
    stats = fetch_stats()
    today = datetime.datetime.now(datetime.timezone.utc).date()
    for name, colors in PALETTES.items():
        with open(os.path.join(here, name), "w", encoding="utf-8") as f:
            f.write(render(art, stats, colors, today))
    print(f"Updated cards: {stats}")


if __name__ == "__main__":
    assert uptime(datetime.date(2023, 7, 22), datetime.date(2026, 12, 1)) == "3 years, 4 months, 9 days"
    assert uptime(datetime.date(2023, 7, 31), datetime.date(2024, 3, 1)) == "7 months, 1 day"
    assert uptime(datetime.date(2024, 1, 31), datetime.date(2024, 12, 31)) == "11 months"
    assert uptime(datetime.date(2026, 12, 1), datetime.date(2026, 12, 1)) == "0 days"
    assert parse_contributions("<h2>\n 1,293\n contributions\n in the last year</h2>") == 1293
    main()
