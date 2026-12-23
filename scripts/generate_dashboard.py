#!/usr/bin/env python3
"""Render a GitHub profile SVG using GitHub's authenticated GraphQL API."""
import argparse
import json
import os
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
API = "https://api.github.com/graphql"
NAVY, PANEL, BORDER = "#0B1628", "#14243A", "#2C3B50"
GOLD, CREAM, MUTED = "#E8C77D", "#F4F1E9", "#A9B8CA"
LEVELS = {"NONE": "#26364A", "FIRST_QUARTILE": "#65583C",
          "SECOND_QUARTILE": "#9E814B", "THIRD_QUARTILE": "#C9A45D",
          "FOURTH_QUARTILE": GOLD}
PROFILE_QUERY = """
query Profile($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    login
    followers { totalCount }
    contributionsCollection(from: $from, to: $to) {
      totalCommitContributions
      totalPullRequestContributions
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount contributionLevel } }
      }
    }
  }
}
"""
REPOS_QUERY = """
query PublicRepositories($login: String!, $cursor: String) {
  user(login: $login) {
    repositories(first: 100, after: $cursor, ownerAffiliations: [OWNER],
                 privacy: PUBLIC, isFork: false) {
      totalCount
      nodes { stargazerCount }
      pageInfo { hasNextPage endCursor }
    }
  }
}
"""


class ApiError(Exception):
    pass


def request(query, variables, token):
    payload = json.dumps({"query": query, "variables": variables}).encode()
    req = Request(API, data=payload, method="POST",
                  headers={"Authorization": f"Bearer {token}",
                           "Content-Type": "application/json",
                           "Accept": "application/json",
                           "User-Agent": "Atharvatelkar-profile-dashboard"})
    try:
        with urlopen(req, timeout=35) as response:
            result = json.load(response)
    except HTTPError as exc:
        raise ApiError(f"GitHub HTTP {exc.code}; check token access or API limits.") from None
    except (URLError, TimeoutError, OSError, ValueError):
        raise ApiError("GitHub API unavailable or returned invalid JSON.") from None
    # Do not print request headers, raw error bodies, tokens, or private repo data.
    if not isinstance(result, dict) or result.get("errors") or not isinstance(result.get("data"), dict):
        raise ApiError("GitHub GraphQL returned errors or incomplete data; check token access.")
    return result["data"]


def window(now):
    return now.date() - timedelta(days=364), now.date()


def collect(login, token, now, api=request):
    first, last = window(now)
    start = datetime.combine(first, datetime.min.time(), timezone.utc)
    profile = api(PROFILE_QUERY, {"login": login, "from": start.isoformat(),
                                  "to": now.isoformat()}, token)["user"]
    if not profile:
        raise ApiError("GitHub user not found.")
    if profile["login"].lower() != login.lower():
        raise ApiError("GitHub returned an unexpected account.")
    coll = profile["contributionsCollection"]
    calendar = coll["contributionCalendar"]
    days = {}
    for week in calendar["weeks"]:
        for day in week["contributionDays"]:
            current = date.fromisoformat(day["date"])
            if first <= current <= last:
                level = day["contributionLevel"]
                if level not in LEVELS or current in days:
                    raise ApiError("Unexpected contribution calendar data.")
                days[current] = (day["contributionCount"], level)
    # Missing days are not zero: never produce a fabricated heatmap.
    if len(days) != 365:
        raise ApiError("GitHub returned an incomplete 365-day contribution calendar.")
    if any(type(count) is not int or count < 0 for count, _ in days.values()):
        raise ApiError("GitHub returned invalid contribution counts.")
    cursor = None
    seen = set()
    stars = 0
    counted = 0
    total = None
    while True:
        data = api(REPOS_QUERY, {"login": login, "cursor": cursor}, token)["user"]
        if not data:
            raise ApiError("GitHub user not found during repository pagination.")
        repos = data["repositories"]
        if total is None:
            total = repos["totalCount"]
        elif total != repos["totalCount"]:
            raise ApiError("Repository count changed during pagination; retry later.")
        for repo in repos["nodes"]:
            count = repo["stargazerCount"]
            if type(count) is not int or count < 0:
                raise ApiError("Invalid repository star count.")
            stars += count
            counted += 1
        if not repos["pageInfo"]["hasNextPage"]:
            break
        cursor = repos["pageInfo"]["endCursor"]
        if not cursor or cursor in seen:
            raise ApiError("GitHub returned an invalid pagination cursor.")
        seen.add(cursor)
    if counted != total:
        raise ApiError("Repository pagination incomplete; retry later.")
    values = [total, stars, profile["followers"]["totalCount"],
              sum(count for count, _ in days.values()),
              coll["totalCommitContributions"], coll["totalPullRequestContributions"]]
    if any(type(v) is not int or v < 0 for v in values):
        raise ApiError("GitHub returned invalid statistics.")
    return {"login": profile["login"], "values": values, "days": days,
            "first": first, "last": last, "updated": now.strftime("%Y-%m-%d")}


def txt(x, y, value, size=18, color=CREAM, weight=400, anchor="start"):
    return (f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
            f'font-weight="{weight}" text-anchor="{anchor}">{escape(str(value))}</text>')


def rect(x, y, w, h, fill, radius=10, stroke="none"):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" '
            f'fill="{fill}" stroke="{stroke}"/>')


def render(data=None):
    chunks = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="514" viewBox="0 0 1000 514" role="img" aria-labelledby="title desc">',
        '<title id="title">Atharva Telkar — GitHub activity dashboard</title>',
        '<desc id="desc">' + escape("Actual GitHub statistics and a 365-day contribution heatmap." if data else
                                    "Awaiting first API refresh; no values are available.") + '</desc>',
        '<style>@media (prefers-reduced-motion: reduce) { .motion { display: none; } }</style>',
        '<g font-family="Verdana,Arial,sans-serif">',
        rect(1, 1, 998, 512, NAVY, 22, BORDER),
        '<path d="M0 112 H1000 M32 28 H68" stroke="#E8C77D" stroke-width="2" opacity=".7"/>',
        '<rect class="motion" x="32" y="111" width="72" height="2" rx="1" fill="#E8C77D"><animate attributeName="x" values="32;896;32" dur="8s" repeatCount="indefinite"/></rect>',
        '<circle class="motion" cx="835" cy="44" r="4" fill="#E8C77D"><animate attributeName="opacity" values=".35;1;.35" dur="3s" repeatCount="indefinite"/></circle>',
        txt(32, 54, "GITHUB ACTIVITY", 29, CREAM, 700),
        txt(32, 82, "Public repositories  /  Contribution history", 15, GOLD, 500),
        txt(968, 49, "API ANALYTICS", 13, GOLD, 700, "end"),
        txt(968, 78, f'Updated {data["updated"]} UTC' if data else "Awaiting first refresh", 13, MUTED, 400, "end"),
    ]
    labels = ["PUBLIC REPOS*", "STARS EARNED*", "FOLLOWERS", "CONTRIBUTIONS", "COMMITS", "PULL REQUESTS"]
    values = data["values"] if data else ["—"] * 6
    for i, (label, value) in enumerate(zip(labels, values)):
        x = 32 + i * 157
        chunks += [rect(x, 134, 151, 91, PANEL, 10, BORDER),
                   txt(x + 12, 156, label, 10, MUTED, 700),
                   f'<path class="motion" d="M{x+12} 213 h127" stroke="#E8C77D" stroke-width="2" stroke-dasharray="22 105" opacity=".5"><animate attributeName="stroke-dashoffset" values="0;-127" dur="5s" begin="{i*0.35}s" repeatCount="indefinite"/></path>',
                   txt(x + 12, 197, f"{value:,}" if isinstance(value, int) else value, 24, GOLD, 700)]
    chunks += [txt(32, 247, "*Owned, public, non-fork repositories. Contributions, commits and PRs cover the last 365 days.", 11, MUTED),
               rect(32, 264, 936, 209, PANEL, 12, BORDER),
               txt(52, 291, "CONTRIBUTION HEATMAP", 13, GOLD, 700)]
    if data:
        first, last = data["first"], data["last"]
        sunday = first - timedelta(days=(first.weekday()+1)%7)
        count_weeks = (last - sunday).days // 7 + 1
        x0, y0, step = 110, 332, 15.2
        for row, label in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
            chunks.append(txt(52, y0 + row*step+10, label, 10, MUTED))
        previous_month = None
        last_label_x = -100
        for col in range(count_weeks):
            week_start = sunday + timedelta(days=col*7)
            month_date = max(first, week_start)
            month = (month_date.year, month_date.month)
            x = x0 + col*step
            if month != previous_month and x-last_label_x > 40:
                chunks.append(txt(x, 320, month_date.strftime("%b"), 10, MUTED))
                previous_month, last_label_x = month, x
            for row in range(7):
                day = week_start + timedelta(days=row)
                if day not in data["days"]:
                    continue
                count, level = data["days"][day]
                y = y0 + row*step
                chunks.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="12" height="12" rx="2" fill="{LEVELS[level]}"><title>{day.isoformat()}: {count} contributions</title></rect>')
        # Decorative traveling outline; actual contribution colors/counts never change.
        chunks.append(f'<rect class="motion" x="{x0-2}" y="{y0-2}" width="16" height="107" rx="4" fill="none" stroke="#E8C77D" stroke-width="1.2" opacity=".75"><animate attributeName="x" values="{x0-2};{x0+(count_weeks-1)*step-2:.1f};{x0-2}" dur="12s" repeatCount="indefinite"/></rect>')
        chunks.append(txt(52, 452, f"{first:%d %b %Y} – {last:%d %b %Y}", 11, MUTED))
        chunks.append(txt(757, 452, "Less", 10, MUTED))
        for j, color in enumerate(LEVELS.values()):
            chunks.append(rect(792+j*17, 440, 13, 13, color, 2))
        chunks.append(txt(884, 452, "More", 10, MUTED))
    else:
        chunks.append('<rect class="motion" x="438" y="417" width="24" height="2" rx="1" fill="#E8C77D"><animate attributeName="x" values="438;538;438" dur="4s" repeatCount="indefinite"/></rect>')
        chunks.extend([txt(500, 371, "Live data appears after the first successful GitHub Actions run.", 16, CREAM, 500, "middle"),
                       txt(500, 400, "No placeholder counts or simulated contribution cells.", 12, MUTED, 400, "middle")])
    chunks += [txt(32, 494, "SOURCE: GITHUB GRAPHQL API  •  Visibility follows the API token and GitHub profile settings.", 10, MUTED),
               '</g></svg>']
    return "\n".join(chunks) + "\n"


def write_atomic(output, content):
    output.parent.mkdir(parents=True, exist_ok=True)
    tmp = output.with_suffix(".svg.tmp")
    try:
        tmp.write_text(content, encoding="utf-8")
        tmp.replace(output)
    finally:
        tmp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--login", default=os.environ.get("GITHUB_LOGIN", "Atharvatelkar"))
    parser.add_argument("--output", type=Path, default=ROOT / "generated/profile-dashboard.svg")
    parser.add_argument("--placeholder", action="store_true", help="Create a blank initial dashboard (never displays numeric data).")
    args = parser.parse_args()
    try:
        if args.placeholder:
            svg = render()
        else:
            token = os.environ.get("PROFILE_READ_TOKEN") or os.environ.get("GITHUB_TOKEN")
            if not token:
                raise ApiError("No API token set. Use GitHub Actions or an environment variable.")
            svg = render(collect(args.login, token, datetime.now(timezone.utc)))
        write_atomic(args.output, svg)
    except (ApiError, KeyError, TypeError, ValueError, OSError):
        # Never echo raw exceptions or partial API responses.
        print("Could not generate dashboard. Check GitHub token access, account, API status and output path. Existing SVG is unchanged.", file=sys.stderr)
        return 1
    print("Dashboard generated successfully.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
