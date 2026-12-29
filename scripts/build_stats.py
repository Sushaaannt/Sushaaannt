#!/usr/bin/env python3
"""Builds assets/stats.svg from PUBLIC GitHub data only.

- contribution calendar: the public profile page (exactly what logged-out visitors see)
- repos / languages: the public REST API (/users/<name>/repos lists public repos only)
No token with private access is used, so private repositories never appear.
Runs daily via .github/workflows/stats.yml (stdlib only).
"""
import datetime as dt, html, json, os, re, sys, urllib.request

USER = "Sushaaannt"
OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "stats.svg")
UA = {"User-Agent": "profile-stats-builder"}
RED, CYAN, PURPLE = "#ff1f4b", "#00e5ff", "#7a3cff"
SANS = "'Segoe UI','Helvetica Neue',Arial,sans-serif"
MONO = "'SF Mono',Menlo,Consolas,'Liberation Mono',monospace"
LANG_COLORS = {"TypeScript": "#4A9BFF", "JavaScript": "#F7DF1E", "Java": "#F89820", "Python": "#FFD43B",
               "HTML": "#FF6A3D", "CSS": "#9d7bff", "Shell": "#5BD13C", "Gherkin": "#23D96C"}

def get(url, as_json=False):
    req = urllib.request.Request(url, headers=dict(UA, **({"Accept": "application/vnd.github+json"} if as_json else {})))
    with urllib.request.urlopen(req, timeout=30) as r:
        data = r.read().decode()
    return json.loads(data) if as_json else data

# ---------- contributions (public calendar) ----------
page = get(f"https://github.com/users/{USER}/contributions")
tips = {m.group(1): m.group(2) for m in re.finditer(r'<tool-tip[^>]*for="([^"]+)"[^>]*>([^<]*)</tool-tip>', page)}
days = {}
for m in re.finditer(r'<td[^>]*class="ContributionCalendar-day"[^>]*>', page):
    tag = m.group(0)
    date = re.search(r'data-date="([^"]+)"', tag).group(1)
    level = int(re.search(r'data-level="(\d)"', tag).group(1))
    tip = tips.get(re.search(r'id="([^"]+)"', tag).group(1), "")
    n = re.match(r'(\d+) contribution', tip)
    days[date] = (int(n.group(1)) if n else 0, level)
dates = sorted(days)
total = sum(c for c, _ in days.values())

def streaks():
    longest = cur = 0
    for d in dates:
        cur = cur + 1 if days[d][0] > 0 else 0
        longest = max(longest, cur)
    current = 0
    for i, d in enumerate(reversed(dates)):
        if days[d][0] > 0: current += 1
        elif i == 0: continue           # today may still be empty
        else: break
    return current, longest
cur_streak, long_streak = streaks()
best_day = max(dates, key=lambda d: days[d][0]) if dates else None

# ---------- public repos & languages ----------
repos = [r for r in get(f"https://api.github.com/users/{USER}/repos?per_page=100&type=owner", True)
         if not r.get("private") and not r.get("fork")]
lang_bytes = {}
for r in repos:
    try:
        for k, v in get(r["languages_url"], True).items():
            lang_bytes[k] = lang_bytes.get(k, 0) + v
    except Exception:
        pass
langs = sorted(lang_bytes.items(), key=lambda kv: -kv[1])[:6]
lang_total = sum(v for _, v in langs) or 1
stars = sum(r.get("stargazers_count", 0) for r in repos)

# ---------- SVG ----------
W, H = 1200, 600
o = []
o.append(f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<defs>
  <linearGradient id="edge" x1="0" x2="1"><stop offset="0" stop-color="{RED}"/><stop offset=".5" stop-color="{PURPLE}"/><stop offset="1" stop-color="{CYAN}"/></linearGradient>
  <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#121220"/><stop offset="1" stop-color="#07070d"/></linearGradient>
  <linearGradient id="tile" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1a1a2a"/><stop offset="1" stop-color="#0c0c15"/></linearGradient>
  <radialGradient id="a1" cx="0%" cy="0%" r="55%"><stop offset="0" stop-color="{RED}" stop-opacity=".16"/><stop offset="1" stop-color="{RED}" stop-opacity="0"/></radialGradient>
  <radialGradient id="a2" cx="100%" cy="100%" r="55%"><stop offset="0" stop-color="{CYAN}" stop-opacity=".14"/><stop offset="1" stop-color="{CYAN}" stop-opacity="0"/></radialGradient>
  <filter id="gl" x="-80%" y="-80%" width="260%" height="260%"><feGaussianBlur stdDeviation="2.5"/></filter>
  <pattern id="grid" width="28" height="28" patternUnits="userSpaceOnUse"><path d="M28 0H0V28" fill="none" stroke="#fff" stroke-opacity=".03"/></pattern>
  <clipPath id="c"><rect width="{W}" height="{H}" rx="24"/></clipPath>
</defs>
<style>
  .k{{font:700 12px {MONO};letter-spacing:2.5px;fill:#8a8aa3}}
  .v{{font:italic 900 46px 'Arial Black','Helvetica Neue',Impact,sans-serif;fill:#fff}}
  .u{{font:700 14px {MONO};fill:#8a8aa3}}
  .h{{font:800 14px {MONO};letter-spacing:3px}}
  .m{{font:600 11px {MONO};fill:#6b6b85;letter-spacing:1px}}
  .lg{{font:700 13px {SANS};fill:#d9d9e6}}
  .pc{{font:600 12px {MONO};fill:#8a8aa3}}
  .in{{animation:in .7s ease-out backwards}}
  @keyframes in{{from{{opacity:0;transform:translateY(8px)}}}}
  .pulse{{animation:p 1.8s ease-in-out infinite}} @keyframes p{{50%{{opacity:.35}}}}
  .bar{{animation:grow 1.4s cubic-bezier(.2,.8,.2,1) backwards}} @keyframes grow{{from{{transform:scaleX(0)}}}}
</style>
<g clip-path="url(#c)">
  <rect width="{W}" height="{H}" fill="url(#bg)"/><rect width="{W}" height="{H}" fill="url(#grid)"/>
  <rect width="{W}" height="{H}" fill="url(#a1)"/><rect width="{W}" height="{H}" fill="url(#a2)"/>
</g>''')

# KPI tiles
kpis = [("CONTRIBUTIONS", f"{total:,}", "last 12 months", RED),
        ("CURRENT STREAK", str(cur_streak), "days in a row", CYAN),
        ("LONGEST STREAK", str(long_streak), "days record", PURPLE),
        ("PUBLIC REPOS", str(len(repos)), (f"{stars} stars earned" if stars else "open source"), "#ffd479")]
TW, TG, X0 = 262, 18, 40
for i, (k, v, u, c) in enumerate(kpis):
    x = X0 + i * (TW + TG)
    o.append(f'''<g class="in" style="animation-delay:{i*0.12:.2f}s"><g transform="translate({x},36)">
  <rect width="{TW}" height="132" rx="20" fill="url(#tile)" stroke="{c}" stroke-opacity=".45"/>
  <rect x="20" y="0" width="{TW-40}" height="1.2" fill="#fff" opacity=".3"/>
  <circle cx="{TW-26}" cy="26" r="5" fill="{c}" class="pulse"/><circle cx="{TW-26}" cy="26" r="9" fill="{c}" opacity=".25" filter="url(#gl)"/>
  <text x="22" y="34" class="k">{k}</text>
  <text x="22" y="90" class="v">{v}</text>
  <text x="22" y="114" class="u">{u}</text>
  <rect x="22" y="122" width="40" height="3" rx="1.5" fill="{c}"/>
</g></g>''')

# heatmap
o.append(f'<text x="{X0}" y="214" class="h" fill="{RED}">// CONTRIBUTION MAP</text>')
if best_day:
    bd = dt.date.fromisoformat(best_day)
    o.append(f'<text x="{W-X0}" y="214" text-anchor="end" class="m">BEST DAY · {days[best_day][0]} ON {bd.strftime("%b %d").upper()}</text>')
COLORS = ["#17172a", "#4a1022", "#8c1736", "#d81e47", "#ff4d6d"]
if dates:
    start = dt.date.fromisoformat(dates[0])
    start -= dt.timedelta(days=(start.weekday() + 1) % 7)       # align to Sunday
    cell, gap = 15, 4
    weeks = ((dt.date.fromisoformat(dates[-1]) - start).days // 7) + 1
    gx = X0 + (W - 2 * X0 - weeks * (cell + gap)) / 2
    gy = 252
    last_month = None
    for d in dates:
        day = dt.date.fromisoformat(d)
        wk = (day - start).days // 7
        wd = (day.weekday() + 1) % 7
        x, y = gx + wk * (cell + gap), gy + wd * (cell + gap)
        if day.day <= 7 and wd == 0 and day.month != last_month:
            o.append(f'<text x="{x:.0f}" y="{gy-10}" class="m">{day.strftime("%b").upper()}</text>')
            last_month = day.month
        lvl = days[d][1]
        glow = f'<rect x="{x:.1f}" y="{y}" width="{cell}" height="{cell}" rx="4" fill="{COLORS[lvl]}" filter="url(#gl)" opacity=".8"/>' if lvl >= 3 else ""
        o.append(f'{glow}<rect x="{x:.1f}" y="{y}" width="{cell}" height="{cell}" rx="4" fill="{COLORS[lvl]}"/>')
    # today marker
    t = dt.date.fromisoformat(dates[-1]); wk = (t - start).days // 7; wd = (t.weekday() + 1) % 7
    o.append(f'<rect class="pulse" x="{gx + wk*(cell+gap) - 2:.1f}" y="{gy + wd*(cell+gap) - 2}" width="{cell+4}" height="{cell+4}" rx="5" fill="none" stroke="{CYAN}" stroke-width="1.5"/>')
    # legend
    lx = W - X0 - 5 * 19 - 70
    o.append(f'<text x="{lx-8}" y="{gy+7*(cell+gap)+18}" text-anchor="end" class="m">LESS</text>')
    for i, c in enumerate(COLORS):
        o.append(f'<rect x="{lx + i*19}" y="{gy+7*(cell+gap)+6}" width="15" height="15" rx="4" fill="{c}"/>')
    o.append(f'<text x="{lx + 5*19 + 4}" y="{gy+7*(cell+gap)+18}" class="m">MORE</text>')

# languages
ly = 446
o.append(f'<text x="{X0}" y="{ly}" class="h" fill="{CYAN}">// LANGUAGES · PUBLIC REPOS</text>')
bx, bw = X0, W - 2 * X0
o.append(f'<rect x="{bx}" y="{ly+20}" width="{bw}" height="14" rx="7" fill="#17172a"/>')
o.append(f'<g class="bar" style="transform-origin:{bx}px 0">')
cx = bx
for name, v in langs:
    w = bw * v / lang_total
    o.append(f'<rect x="{cx:.1f}" y="{ly+20}" width="{max(w-3,2):.1f}" height="14" rx="7" fill="{LANG_COLORS.get(name, "#cfcfe0")}"/>')
    cx += w
o.append('</g>')
cols = 3
for i, (name, v) in enumerate(langs):
    x = bx + (i % cols) * (bw / cols); y = ly + 70 + (i // cols) * 30
    c = LANG_COLORS.get(name, "#cfcfe0")
    o.append(f'<circle cx="{x+6:.0f}" cy="{y-5}" r="6" fill="{c}"/><circle cx="{x+6:.0f}" cy="{y-5}" r="9" fill="{c}" opacity=".3" filter="url(#gl)"/>'
             f'<text x="{x+22:.0f}" y="{y}" class="lg">{html.escape(name)}</text>'
             f'<text x="{x+22+len(name)*8.5+10:.0f}" y="{y}" class="pc">{100*v/lang_total:.1f}%</text>')

o.append(f'<text x="{W-X0}" y="{H-20}" text-anchor="end" class="m">UPDATED {dt.date.today().strftime("%d %b %Y").upper()} · PUBLIC ACTIVITY</text>')
o.append(f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="23" fill="none" stroke="url(#edge)" stroke-opacity=".55" stroke-width="1.5"/>')
o.append('</svg>')
open(OUT, "w").write("\n".join(o))
print(f"stats.svg: {total} contributions, streak {cur_streak}/{long_streak}, {len(repos)} public repos, langs {[l for l,_ in langs]}")
