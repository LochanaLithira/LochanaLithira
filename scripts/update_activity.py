"""Draw the last 31 days of GitHub contributions as an animated "heartbeat" graph.

Reads the public contributions calendar, so it needs no token or extra packages.
Usage: python scripts/update_activity.py [username] [output.svg]
"""
import datetime as dt
import html
import os
import re
import sys
import urllib.request

USER = sys.argv[1] if len(sys.argv) > 1 else os.environ["GITHUB_REPOSITORY_OWNER"]
OUT = sys.argv[2] if len(sys.argv) > 2 else "assets/activity-heartbeat.svg"
TITLE = "Lochana's GitHub Activity Graph"
DAYS = 31

W, H = 1200, 420
X0, X1, Y0, Y1 = 90, 1150, 80, 350
GREEN, BG = "#00FF00", "#0D1117"
FONT = "'Segoe UI', Ubuntu, 'Helvetica Neue', Arial, sans-serif"


def fetch_days():
    req = urllib.request.Request(
        f"https://github.com/users/{USER}/contributions",
        headers={"User-Agent": "Mozilla/5.0", "Accept-Language": "en"},
    )
    page = urllib.request.urlopen(req, timeout=30).read().decode("utf-8")
    dates = {}
    for cell in re.findall(r"<td[^>]*ContributionCalendar-day[^>]*>", page):
        date = re.search(r'data-date="([\d-]+)"', cell)
        cell_id = re.search(r'\sid="([^"]+)"', cell)
        if date and cell_id:
            dates[cell_id[1]] = date[1]
    counts = {}
    for cell_id, tip in re.findall(r'<tool-tip[^>]*\sfor="([^"]+)"[^>]*>([^<]*)<', page):
        if cell_id in dates:
            number = re.match(r"\s*([\d,]+) contribution", tip)
            if number or tip.strip().startswith("No contributions"):
                counts[dates[cell_id]] = int(number[1].replace(",", "")) if number else 0
    # Stop here, keeping the old image, if GitHub changed its page.
    if len(counts) < 300 or len(counts) != len(dates):
        sys.exit(f"Could not read the calendar ({len(counts)} of {len(dates)} days).")
    return sorted(counts.items())[-DAYS:]


def draw(days):
    values = [count for _, count in days]
    peak = max(max(values), 5)
    step = next(s for s in (1, 2, 5, 10, 20, 25, 50, 100, 200, 500, 1000) if peak / s <= 10)
    top = -(-peak // step) * step
    dx = (X1 - X0) / (len(days) - 1)
    points = [(X0 + i * dx, Y1 - v / top * (Y1 - Y0)) for i, v in enumerate(values)]

    line = f"M{points[0][0]:.1f} {points[0][1]:.1f}"
    for (ax, ay), (bx, by) in zip(points, points[1:]):
        mid = (ax + bx) / 2
        line += f"C{mid:.1f} {ay:.1f} {mid:.1f} {by:.1f} {bx:.1f} {by:.1f}"

    grid, labels = "", ""
    for v in range(0, top + 1, step):
        y = Y1 - v / top * (Y1 - Y0)
        grid += f"M{X0} {y:.1f}H{X1}"
        labels += f'<text x="{X0 - 10}" y="{y + 5:.1f}" text-anchor="end">{v}</text>'
    for (x, _), (date, _) in zip(points, days):
        grid += f"M{x:.1f} {Y0}V{Y1}"
        labels += f'<text x="{x:.1f}" y="{Y1 + 21}" text-anchor="middle">{dt.date.fromisoformat(date).day}</text>'
    dots = "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5"/>' for x, y in points)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{html.escape(TITLE)}: {sum(values)} contributions in the last {len(days)} days">
<style>
text{{font:600 14px {FONT};fill:{GREEN}}}
.title{{font-size:20px;fill:#FFFFFF}}
.beat{{fill:none;stroke-linecap:round;stroke-linejoin:round;stroke-dasharray:60 1040;animation:beat 9s linear infinite}}
@keyframes beat{{from{{stroke-dashoffset:60}}to{{stroke-dashoffset:-1040}}}}
@media(prefers-reduced-motion:reduce){{.beat{{display:none}}}}
</style>
<defs><filter id="glow" filterUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}"><feGaussianBlur stdDeviation="7"/></filter></defs>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" fill="{BG}" stroke="#8b949e" stroke-opacity=".8"/>
<text class="title" x="{W / 2}" y="41" text-anchor="middle">{html.escape(TITLE)}</text>
<path d="{grid}" stroke="{GREEN}" stroke-opacity=".32" stroke-dasharray="2 2"/>
{labels}
<text x="{(X0 + X1) / 2}" y="{H - 22}" text-anchor="middle">Days</text>
<text transform="translate(31 {(Y0 + Y1) / 2}) rotate(-90)" text-anchor="middle">Contributions</text>
<path d="{line}V{Y1}H{X0}Z" fill="#FFFFFF" fill-opacity=".1"/>
<path d="{line}" fill="none" stroke="{GREEN}" stroke-width="4"/>
<g fill="{GREEN}">{dots}</g>
<path class="beat" pathLength="1000" d="{line}" stroke="#7CFF7C" stroke-width="16" filter="url(#glow)"/>
<path class="beat" pathLength="1000" d="{line}" stroke="#FFFFFF" stroke-width="5"/>
</svg>
"""


if __name__ == "__main__":
    last_days = fetch_days()
    with open(OUT, "w", encoding="utf-8", newline="\n") as file:
        file.write(draw(last_days))
    print(f"{OUT}: {last_days[0][0]} to {last_days[-1][0]}, {sum(c for _, c in last_days)} contributions")
