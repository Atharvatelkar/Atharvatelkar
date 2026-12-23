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
INK, PANEL, BORDER = "#111132", "#1b1942", "#383564"
CYAN, WHITE, MUTED = "#54e8ff", "#fffaf6", "#c5c4e5"
ACCENTS = (CYAN, "#ffcf78", "#ff9ed1", "#66f1c6", "#cba0ff", "#ffa383")
LEVELS = {"NONE": "#323059", "FIRST_QUARTILE": "#6855c7",
          "SECOND_QUARTILE": "#b086ff", "THIRD_QUARTILE": "#ff8bb7",
          "FOURTH_QUARTILE": "#ffcf78"}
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


def txt(x, y, value, size=18, color=WHITE, weight=400, anchor="start"):
    return (f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
            f'font-weight="{weight}" text-anchor="{anchor}">{escape(str(value))}</text>')


def rect(x, y, w, h, fill, radius=10, stroke="none"):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" '
            f'fill="{fill}" stroke="{stroke}"/>')


def render(data=None):
    chunks = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="400" viewBox="0 0 1000 400" role="img" aria-labelledby="title desc">',
        '<title id="title">Atharva Telkar — GitHub activity</title>',
        '<desc id="desc">' + ("Public metrics and 365 days of contributions." if data else
                               "Awaiting first API refresh.") + '</desc>',
        '<style>@media (prefers-reduced-motion: reduce) { .motion { display: none; } }</style>',
        '<g font-family="Arial,sans-serif">',
        rect(1, 1, 998, 398, INK, 20, BORDER),
    ]
    labels = ["Public repos*", "Stars earned*", "Followers", "Contributions", "Commits", "Pull requests"]
    values = data["values"] if data else ["—"] * 6
    for i, (label, value, accent) in enumerate(zip(labels, values, ACCENTS)):
        x = 100 + i * 160
        if i:
            chunks.append(f'<path d="M{x-80} 28v60" stroke="{BORDER}"/>')
        chunks.extend([
            txt(x, 56, f"{value:,}" if isinstance(value, int) else value, 35, accent, 700, "middle"),
            txt(x, 83, label, 17, WHITE, 400, "middle"),
            f'<rect class="motion" x="{x-12}" y="97" width="24" height="3" fill="{accent}">'
            f'<animate attributeName="opacity" values=".25;1;.25" dur="6s" begin="-{i}s" repeatCount="indefinite"/></rect>',
        ])
    chunks.extend([
        rect(22, 119, 956, 231, PANEL, 14),
        '<path d="M47 142h6v-6h5v6h6v5h-6v6h-5v-6h-6z" fill="#54e8ff"/>',
        txt(76, 152, "Contribution calendar", 21, WHITE, 700),
        txt(950, 151, f'Updated {data["updated"]} UTC' if data else "Awaiting first refresh", 15, MUTED, 400, "end"),
        '<path class="motion" d="M22 121H978" stroke="#b086ff" stroke-dasharray="80 876" opacity=".5">'
        '<animate attributeName="stroke-dashoffset" values="80;-876" dur="16s" repeatCount="indefinite"/></path>',
        '<circle class="motion" cx="755" cy="145" r="4" fill="#66f1c6">'
        '<animate attributeName="opacity" values=".3;1;.3" dur="4s" repeatCount="indefinite"/></circle>',
    ])
    if data:
        first, last = data["first"], data["last"]
        sunday = first - timedelta(days=(first.weekday()+1)%7)
        count_weeks = (last - sunday).days // 7 + 1
        x0, y0, step = 102, 196, 16
        for row, label in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
            chunks.append(txt(52, y0 + row*step+11, label, 14, MUTED))
        previous_month = None
        last_label_x = -100
        for col in range(count_weeks):
            week_start = sunday + timedelta(days=col*7)
            month_date = max(first, week_start)
            month = (month_date.year, month_date.month)
            x = x0 + col*step
            if month != previous_month and x-last_label_x > 40:
                chunks.append(txt(x, 184, month_date.strftime("%b"), 14, MUTED))
                previous_month, last_label_x = month, x
            for row in range(7):
                day = week_start + timedelta(days=row)
                if day not in data["days"]:
                    continue
                count, level = data["days"][day]
                y = y0 + row*step
                chunks.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="13" height="13" rx="2" fill="{LEVELS[level]}"><title>{day.isoformat()}: {count} contributions</title></rect>')
        # Decorative traveling outline; actual contribution colors/counts never change.
        chunks.append(f'<rect class="motion" x="{x0-2}" y="{y0-2}" width="17" height="113" rx="4" fill="none" stroke="#54e8ff" stroke-width="1.2" opacity=".75"><animate attributeName="x" values="{x0-2};{x0+(count_weeks-1)*step-2:.1f};{x0-2}" dur="12s" repeatCount="indefinite"/></rect>')
        chunks.append(txt(52, 331, f"{first:%d %b %Y} – {last:%d %b %Y}", 14, MUTED))
        chunks.append(txt(780, 331, "Less", 14, MUTED))
        for j, color in enumerate(LEVELS.values()):
            chunks.append(rect(820+j*17, 319, 13, 13, color, 2))
        chunks.append(txt(910, 331, "More", 14, MUTED))
    else:
        chunks.append(txt(500, 255, "The calendar will appear after the first successful refresh.", 18, MUTED, 400, "middle"))
    chunks += [txt(500, 380, "*Owned public repositories, excluding forks. Contributions, commits and pull requests cover 365 days.",
                   15, MUTED, 400, "middle"), '</g></svg>']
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
