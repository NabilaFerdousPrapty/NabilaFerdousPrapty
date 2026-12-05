#!/usr/bin/env python3
"""Generate images/languages.svg: top languages (by bytes) across a user's public, non-fork repos.

Runs inside GitHub Actions using the built-in GITHUB_TOKEN. Standard library only.
"""
import json, os, sys, urllib.request
from xml.sax.saxutils import escape

USER = os.environ.get("GH_USER", "NabilaFerdousPrapty")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
EXCLUDE = {s.strip() for s in os.environ.get("EXCLUDE_LANGS", "").split(",") if s.strip()}
TOP = 8
OUT = os.environ.get("OUT", "images/languages.svg")

COLORS = {
    "JavaScript": "#f1e05a", "TypeScript": "#3178c6", "Python": "#3572A5", "HTML": "#e34c26",
    "CSS": "#563d7c", "Jupyter Notebook": "#DA5B0B", "C": "#555555", "C++": "#f34b7d",
    "Java": "#b07219", "Kotlin": "#A97BFF", "Dart": "#00B4AB", "Shell": "#89e051",
    "TeX": "#3D6117", "SCSS": "#c6538c", "PHP": "#4F5D95", "Go": "#00ADD8", "Rust": "#dea584",
    "MATLAB": "#e16737", "Verilog": "#b2b7f8", "VHDL": "#adb2cb", "Astro": "#ff5a03",
    "Vue": "#41b883", "Swift": "#F05138", "Ruby": "#701516", "R": "#198CE7",
}

def api(path):
    req = urllib.request.Request("https://api.github.com" + path, headers={
        "Accept": "application/vnd.github+json", "User-Agent": "profile-readme-languages",
        **({"Authorization": f"Bearer {TOKEN}"} if TOKEN else {}),
    })
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

def collect():
    totals, page = {}, 1
    while True:
        repos = api(f"/users/{USER}/repos?per_page=100&type=owner&page={page}")
        if not repos:
            break
        for r in repos:
            if r.get("fork"):
                continue
            for lang, n in api(f"/repos/{USER}/{r['name']}/languages").items():
                if lang not in EXCLUDE:
                    totals[lang] = totals.get(lang, 0) + n
        page += 1
    return totals

def render(totals):
    W, PAD = 495, 25
    items = sorted(totals.items(), key=lambda kv: -kv[1])
    total = sum(totals.values())
    if total:
        top = items[:TOP]
        rest = total - sum(n for _, n in top)
        if rest > 0:
            top.append(("Other", rest))
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{{H}}" viewBox="0 0 {W} {{H}}" role="img" aria-label="Top languages">',
             f'<rect x="0.5" y="0.5" width="{W-1}" height="{{Hb}}" rx="10" fill="#0d1117" stroke="#30363d"/>',
             f'<text x="{PAD}" y="35" fill="#e6edf3" font-family="Segoe UI, Ubuntu, Helvetica, Arial, sans-serif" font-size="18" font-weight="700">Top Languages</text>']
    if not total:
        parts.append(f'<text x="{PAD}" y="70" fill="#8b949e" font-family="Segoe UI, Ubuntu, Helvetica, Arial, sans-serif" font-size="13">Language stats appear after the first workflow run.</text>')
        H = 95
    else:
        # stacked bar
        x, bar_y = PAD, 52
        bw = W - 2 * PAD
        parts.append(f'<clipPath id="c"><rect x="{PAD}" y="{bar_y}" width="{bw}" height="10" rx="5"/></clipPath><g clip-path="url(#c)">')
        for lang, n in top:
            w = bw * n / total
            parts.append(f'<rect x="{x:.2f}" y="{bar_y}" width="{w + 0.5:.2f}" height="10" fill="{COLORS.get(lang, "#8b949e")}"/>')
            x += w
        parts.append('</g>')
        # legend, two columns
        colw = (W - 2 * PAD) / 2
        for i, (lang, n) in enumerate(top):
            cx = PAD + (i % 2) * colw
            cy = 92 + (i // 2) * 26
            pct = 100 * n / total
            parts.append(f'<circle cx="{cx + 6:.1f}" cy="{cy - 4}" r="6" fill="{COLORS.get(lang, "#8b949e")}"/>')
            parts.append(f'<text x="{cx + 20:.1f}" y="{cy}" fill="#c9d1d9" font-family="Segoe UI, Ubuntu, Helvetica, Arial, sans-serif" font-size="13">{escape(lang)}</text>')
            parts.append(f'<text x="{cx + colw - 20:.1f}" y="{cy}" text-anchor="end" fill="#8b949e" font-family="Segoe UI, Ubuntu, Helvetica, Arial, sans-serif" font-size="13">{pct:.1f}%</text>')
        rows = (len(top) + 1) // 2
        H = 92 + rows * 26 + 8
    svg = "\n".join(parts) + "\n</svg>\n"
    return svg.replace("{H}", str(H)).replace("{Hb}", str(H - 1))

if __name__ == "__main__":
    data = {} if os.environ.get("PLACEHOLDER") else collect()
    os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
    open(OUT, "w", encoding="utf-8").write(render(data))
    print("wrote", OUT, {k: v for k, v in sorted(data.items(), key=lambda kv: -kv[1])[:TOP]})
