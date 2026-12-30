#!/usr/bin/env python3
"""Render assets/stats.svg from the GitHub API (stdlib only).

Run by .github/workflows/stats.yml once a day.
"""
import json
import os
import sys
import urllib.request
from pathlib import Path

API = "https://api.github.com"
TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
USER = os.environ.get("GH_USER", "baouleerqewrtyew123-cloud")
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "stats.svg"          # kept for backwards compatibility (ru)
OUTS = {lang: ROOT / "assets" / f"stats-{lang}.svg" for lang in ("en", "ru")}

# Crimson brand colour for Kotlin, plus Catppuccin Mocha accents so the
# 1% slices stay distinguishable next to each other.
LANG_COLORS = {
    "Kotlin": "#ff4d6d",
    "Go": "#fab387",
    "Python": "#89b4fa",
    "Java": "#f9e2af",
    "Shell": "#a6e3a1",
    "Batchfile": "#94e2d5",
    "Other": "#8a7a82",
}

FONT = "'Segoe UI', -apple-system, BlinkMacSystemFont, 'Helvetica Neue', Arial, sans-serif"
MONO = "ui-monospace, 'JetBrains Mono', 'SF Mono', Consolas, monospace"


def get(path):
    req = urllib.request.Request(API + path, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": "profile-stats",
    })
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def collect():
    repos = [r for r in get(f"/users/{USER}/repos?per_page=100&type=owner") if not r.get("fork")]
    stars = sum(r.get("stargazers_count", 0) for r in repos)
    langs = {}
    apk_releases = 0
    for r in repos:
        try:
            for k, v in get(f"/repos/{USER}/{r['name']}/languages").items():
                langs[k] = langs.get(k, 0) + v
        except Exception:
            pass
        try:
            for rel in get(f"/repos/{USER}/{r['name']}/releases?per_page=100"):
                if any(a.get("name", "").lower().endswith(".apk") for a in rel.get("assets", [])):
                    apk_releases += 1
        except Exception:
            pass
    return dict(repos=len(repos), stars=stars, apk_releases=apk_releases, langs=langs)


STRINGS = {
    "en": dict(
        other="other", header="LANGUAGES BY CODE VOLUME",
        repos="repositories", apk="APK releases", stars="stars",
        footer="auto-updated daily via github actions",
    ),
    "ru": dict(
        other="прочее", header="ЯЗЫКИ ПО ОБЪЁМУ КОДА",
        repos="репозиториев", apk="APK-релизов", stars="звёзд",
        footer="обновляется автоматически через github actions",
    ),
}


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def build(data, lang="ru"):
    t = STRINGS[lang]
    langs = data["langs"]
    total = sum(langs.values()) or 1
    # top 3 languages + everything else merged
    top = sorted(langs.items(), key=lambda kv: -kv[1])
    main = [(k, v) for k, v in top[:3]]
    rest = sum(v for _, v in top[3:])
    if rest:
        main.append((t["other"], rest))
    pct = [(k, v * 100.0 / total) for k, v in main]

    W, H = 1280, 190
    bar_x, bar_y, bar_w, bar_h = 44, 62, 620, 16

    segs = []
    cx = bar_x
    for i, (name, p) in enumerate(pct):
        w = bar_w * p / 100.0
        color = LANG_COLORS.get(name, LANG_COLORS["Other"])
        segs.append(f'<rect x="{cx:.2f}" y="{bar_y}" width="{max(w, 0):.2f}" height="{bar_h}" fill="{color}"/>')
        cx += w

    legend = []
    slot = bar_w / max(len(pct), 1)
    for i, (name, p) in enumerate(pct):
        x = bar_x + i * slot
        color = LANG_COLORS.get(name, LANG_COLORS["Other"])
        legend.append(
            f'<circle cx="{x + 5:.1f}" cy="107" r="4.5" fill="{color}"/>'
            f'<text x="{x + 16:.1f}" y="112" font-family="{FONT}" font-size="13.5" fill="#f5eef0">'
            f'{esc(name)} <tspan fill="#a48e94">{p:.0f}%</tspan></text>'
        )

    # zero values are skipped: a big "0 stars" reads like a sad scoreboard
    tiles = [t for t in [
        (data["repos"], t["repos"], "#ff4d6d"),
        (data["apk_releases"], t["apk"], "#fab387"),
        (data["stars"], t["stars"], "#f5c2e7"),
    ] if t[0]]
    tiles_svg = []
    tw, th, gap, ty = 164, 78, 16, 56
    tx0 = W - 44 - (len(tiles) * tw + max(len(tiles) - 1, 0) * gap)
    for i, (num, cap, color) in enumerate(tiles):
        x = tx0 + i * (tw + gap)
        tiles_svg.append(
            f'<rect x="{x}" y="{ty}" width="{tw}" height="{th}" rx="16" fill="#ffffff" fill-opacity="0.05" '
            f'stroke="#ffffff" stroke-opacity="0.14" stroke-width="1"/>'
            f'<text x="{x + tw / 2:.1f}" y="{ty + 42}" text-anchor="middle" font-family="{FONT}" '
            f'font-size="30" font-weight="800" fill="{color}">{num}</text>'
            f'<text x="{x + tw / 2:.1f}" y="{ty + 64}" text-anchor="middle" font-family="{FONT}" '
            f'font-size="12.5" fill="#a48e94">{esc(cap)}</text>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" fill="none" role="img">
<defs>
<linearGradient id="sbg" x1="0" y1="0" x2="1" y2="1">
  <stop offset="0" stop-color="#2a1a21"/>
  <stop offset="0.55" stop-color="#151013"/>
  <stop offset="1" stop-color="#0f0b0d"/>
</linearGradient>
<linearGradient id="sstroke" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#ffffff" stop-opacity="0.30"/>
  <stop offset="0.4" stop-color="#ffffff" stop-opacity="0.06"/>
  <stop offset="1" stop-color="#ffffff" stop-opacity="0.13"/>
</linearGradient>
<filter id="sblur" x="-80%" y="-80%" width="260%" height="260%"><feGaussianBlur stdDeviation="48"/></filter>
<clipPath id="sround"><rect width="{W}" height="{H}" rx="22"/></clipPath>
<clipPath id="sbar"><rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="8"/></clipPath>
</defs>
<rect width="{W}" height="{H}" rx="22" fill="url(#sbg)"/>
<circle cx="120" cy="0" r="130" fill="#ff4d6d" opacity="0.16" filter="url(#sblur)" clip-path="url(#sround)"/>
<circle cx="1180" cy="190" r="130" fill="#e0233f" opacity="0.15" filter="url(#sblur)" clip-path="url(#sround)"/>
<rect x="0.75" y="0.75" width="{W - 1.5}" height="{H - 1.5}" rx="21.5" fill="none" stroke="url(#sstroke)" stroke-width="1.5"/>
<text x="{bar_x}" y="42" font-family="{MONO}" font-size="11.5" letter-spacing="1.6" fill="#a48e94">{esc(t["header"])}</text>
<rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="8" fill="#2e2226"/>
<g clip-path="url(#sbar)">{"".join(segs)}</g>
{"".join(legend)}
{"".join(tiles_svg)}
<text x="{W / 2:.0f}" y="172" text-anchor="middle" font-family="{MONO}" font-size="10.5" letter-spacing="1" fill="#6e5a61">{esc(t["footer"])}</text>
</svg>
'''


def main():
    try:
        data = collect()
    except Exception as e:  # keep the old svg if the API is unhappy
        print(f"stats: failed to collect: {e}", file=sys.stderr)
        raise SystemExit(1)
    for lang, path in OUTS.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        old = path.read_text(encoding="utf-8") if path.exists() else ""
        new = build(data, lang)
        if new != old:
            path.write_text(new, encoding="utf-8")
            print(f"{path.name} updated:", data)
        else:
            print(f"{path.name} unchanged")


if __name__ == "__main__":
    main()
