"""Draw the GitHub contribution calendar as an SVG in GitHub's dark-theme colours."""
import datetime
import json
import os
import sys
import urllib.request

USER = os.environ.get("GH_USER", "SahaAditya")
TOKEN = os.environ["GITHUB_TOKEN"]
OUT_DIR = sys.argv[1] if len(sys.argv) > 1 else "assets"

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date weekday contributionCount contributionLevel } }
      }
    }
  }
}
"""

# GitHub's own palettes: (empty..max greens, background, border, text, muted)
THEMES = {
    "dark": (["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"], "#0d1117", "#30363d", "#e6edf3", "#9198a1"),
    "light": (["#ebedf0", "#9be9a8", "#40c463", "#30a14e", "#216e39"], "#ffffff", "#d0d7de", "#1f2328", "#59636e"),
}
LEVELS = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]

req = urllib.request.Request(
    "https://api.github.com/graphql",
    data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
    headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json"},
)
with urllib.request.urlopen(req) as resp:
    cal = json.load(resp)["data"]["user"]["contributionsCollection"]["contributionCalendar"]

weeks = cal["weeks"]
total = cal["totalContributions"]

for theme, (COLORS, BG, BORDER, TEXT, MUTED) in THEMES.items():
    OUT = os.path.join(OUT_DIR, "contrib.svg" if theme == "dark" else "contrib-light.svg")
    CELL, GAP = 11, 3
    STEP = CELL + GAP
    LEFT, TOP, PAD = 44, 58, 20
    width = LEFT + len(weeks) * STEP + PAD
    height = TOP + 7 * STEP + 44

    font = "font-family=\"-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif\""
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        f'<rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="10" fill="{BG}" stroke="{BORDER}"/>',
        f'<text x="{PAD}" y="30" fill="{TEXT}" font-size="15" font-weight="600" {font}>'
        f'{total} contributions in the last year</text>',
    ]

    # Month labels
    last_month = None
    for i, week in enumerate(weeks):
        d = datetime.date.fromisoformat(week["contributionDays"][0]["date"])
        if d.month != last_month and i < len(weeks) - 1:
            if last_month is not None or d.day <= 7:
                parts.append(
                    f'<text x="{LEFT + i * STEP}" y="{TOP - 8}" fill="{MUTED}" font-size="10" {font}>'
                    f'{d.strftime("%b")}</text>'
                )
            last_month = d.month

    # Weekday labels
    for row, name in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        parts.append(
            f'<text x="{PAD - 6}" y="{TOP + row * STEP + 9}" fill="{MUTED}" font-size="10" {font}>{name}</text>'
        )

    # Cells
    for i, week in enumerate(weeks):
        for day in week["contributionDays"]:
            x, y = LEFT + i * STEP, TOP + day["weekday"] * STEP
            n = day["contributionCount"]
            parts.append(
                f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="2" '
                f'fill="{COLORS[LEVELS.index(day["contributionLevel"])]}" >'
                f'<title>{n} contribution{"" if n == 1 else "s"} on {day["date"]}</title></rect>'
            )

    # Legend
    lx = width - PAD - 5 * STEP - 30
    ly = TOP + 7 * STEP + 14
    parts.append(f'<text x="{lx - 30}" y="{ly + 9}" fill="{MUTED}" font-size="10" {font}>Less</text>')
    for k, level in enumerate(COLORS):
        parts.append(
            f'<rect x="{lx + k * STEP}" y="{ly}" width="{CELL}" height="{CELL}" rx="2" fill="{level}"/>'
        )
    parts.append(f'<text x="{lx + 5 * STEP + 2}" y="{ly + 9}" fill="{MUTED}" font-size="10" {font}>More</text>')

    parts.append("</svg>")
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(parts))
    print(f"Wrote {OUT}: {total} contributions, {len(weeks)} weeks")
