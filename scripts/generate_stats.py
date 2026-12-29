#!/usr/bin/env python3
"""Generate Dracula-themed GitHub profile stats and top languages SVGs.

Uses only the Python 3 standard library and the built-in GITHUB_TOKEN so that
the profile README never depends on unstable third-party proxy servers.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from html import escape
import json
import os
from pathlib import Path
import re
import sys
from typing import Any
import urllib.error
import urllib.request

GITHUB_GRAPHQL_URL = "https://api.github.com/graphql"
USERNAME_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?$")
HEX_COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")

# Dracula palette
BG_COLOR = "#282a36"
BORDER_COLOR = "#44475a"
TITLE_COLOR = "#bd93f9"
TEXT_COLOR = "#f8f8f2"
MUTED_COLOR = "#6272a4"
ACCENT_PINK = "#ff79c6"
ACCENT_CYAN = "#8be9fd"
ACCENT_GREEN = "#50fa7b"
ACCENT_YELLOW = "#f1fa8c"
ACCENT_ORANGE = "#ffb86c"
ACCENT_PURPLE = "#bd93f9"

PROFILE_QUERY = """
query($login: String!) {
  user(login: $login) {
    login
    name
    followers {
      totalCount
    }
    allPublicRepos: repositories(ownerAffiliations: OWNER, privacy: PUBLIC) {
      totalCount
    }
    ownedRepos: repositories(
      first: 100
      ownerAffiliations: OWNER
      isFork: false
      privacy: PUBLIC
      orderBy: { field: UPDATED_AT, direction: DESC }
    ) {
      nodes {
        name
        stargazerCount
        languages(first: 10, orderBy: { field: SIZE, direction: DESC }) {
          edges {
            size
            node {
              name
              color
            }
          }
        }
      }
    }
    contributionsCollection {
      contributionYears
    }
  }
}
"""


@dataclass(frozen=True)
class LanguageStat:
    name: str
    color: str
    size: int
    percentage: float


@dataclass(frozen=True)
class ProfileStats:
    username: str
    public_repos: int
    total_stars: int
    total_commits: int
    total_prs: int
    total_issues: int
    followers: int
    top_languages: tuple[LanguageStat, ...]


def validate_username(username: str) -> str:
    if not USERNAME_RE.match(username):
        raise ValueError(f"Invalid GitHub username: {username!r}")
    return username


def sanitize_color(color: str | None, fallback: str = ACCENT_CYAN) -> str:
    if color and HEX_COLOR_RE.match(color):
        return color
    return fallback


def format_number(value: int) -> str:
    if value >= 1_000_000:
        return f"{value / 1_000_000:.1f}M"
    if value >= 10_000:
        return f"{value / 1_000:.1f}k"
    return f"{value:,}"


def graphql_request(query: str, variables: dict[str, Any], token: str) -> dict[str, Any]:
    payload = json.dumps({"query": query, "variables": variables}).encode("utf-8")
    req = urllib.request.Request(
        GITHUB_GRAPHQL_URL,
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "FreddyRamirez202-Profile-Stats-Generator/1.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"GitHub GraphQL HTTP error: {exc.code}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"GitHub GraphQL connection error: {exc.reason}") from exc

    if body.get("errors"):
        messages = "; ".join(err.get("message", "Unknown error") for err in body["errors"])
        raise RuntimeError(f"GitHub GraphQL returned errors: {messages}")
    data = body.get("data")
    if not isinstance(data, dict):
        raise RuntimeError("GitHub GraphQL response missing 'data' object")
    return data


def build_yearly_contributions_query(years: list[int]) -> str:
    valid_years = sorted({int(y) for y in years if 2008 <= int(y) <= 2100})
    if not valid_years:
        return """
        query($login: String!) {
          user(login: $login) {
            y_default: contributionsCollection {
              totalCommitContributions
              totalPullRequestContributions
              totalIssueContributions
            }
          }
        }
        """

    blocks = []
    for year in valid_years:
        blocks.append(
            f'    y_{year}: contributionsCollection('
            f'from: "{year}-01-01T00:00:00Z", to: "{year}-12-31T23:59:59Z") {{\n'
            f"      totalCommitContributions\n"
            f"      totalPullRequestContributions\n"
            f"      totalIssueContributions\n"
            f"    }}"
        )
    joined = "\n".join(blocks)
    return f"query($login: String!) {{\n  user(login: $login) {{\n{joined}\n  }}\n}}"


def aggregate_stats(
    profile_data: dict[str, Any],
    contributions_data: dict[str, Any],
    max_languages: int = 6,
) -> ProfileStats:
    user = profile_data.get("user")
    if not isinstance(user, dict):
        raise ValueError("Missing 'user' object in profile data")

    username = validate_username(str(user.get("login") or ""))
    public_repos = int((user.get("allPublicRepos") or {}).get("totalCount") or 0)
    followers = int((user.get("followers") or {}).get("totalCount") or 0)

    total_stars = 0
    lang_totals: dict[str, int] = {}
    lang_colors: dict[str, str] = {}

    for repo in (user.get("ownedRepos") or {}).get("nodes") or []:
        if not isinstance(repo, dict):
            continue
        total_stars += int(repo.get("stargazerCount") or 0)
        for edge in (repo.get("languages") or {}).get("edges") or []:
            if not isinstance(edge, dict) or not isinstance(edge.get("node"), dict):
                continue
            size = int(edge.get("size") or 0)
            if size <= 0:
                continue
            lang_name = str(edge["node"].get("name") or "Other")
            lang_totals[lang_name] = lang_totals.get(lang_name, 0) + size
            if lang_name not in lang_colors:
                lang_colors[lang_name] = sanitize_color(edge["node"].get("color"))

    total_bytes = sum(lang_totals.values())
    sorted_langs = sorted(lang_totals.items(), key=lambda item: (-item[1], item[0]))[:max_languages]
    top_languages = tuple(
        LanguageStat(
            name=name,
            color=lang_colors.get(name, ACCENT_CYAN),
            size=size,
            percentage=round((size / total_bytes) * 100.0, 1) if total_bytes > 0 else 0.0,
        )
        for name, size in sorted_langs
    )

    total_commits = 0
    total_prs = 0
    total_issues = 0
    contrib_user = contributions_data.get("user") or {}
    if isinstance(contrib_user, dict):
        for key, collection in contrib_user.items():
            if not isinstance(collection, dict) or not key.startswith("y_"):
                continue
            total_commits += int(collection.get("totalCommitContributions") or 0)
            total_prs += int(collection.get("totalPullRequestContributions") or 0)
            total_issues += int(collection.get("totalIssueContributions") or 0)

    return ProfileStats(
        username=username,
        public_repos=public_repos,
        total_stars=total_stars,
        total_commits=total_commits,
        total_prs=total_prs,
        total_issues=total_issues,
        followers=followers,
        top_languages=top_languages,
    )


def render_stats_svg(stats: ProfileStats) -> str:
    safe_user = escape(stats.username, quote=True)
    title = f"{safe_user}'s GitHub Stats"

    metrics = [
        ("Public Repos", format_number(stats.public_repos), ACCENT_CYAN, 28, 74),
        ("Total Stars", format_number(stats.total_stars), ACCENT_YELLOW, 260, 74),
        ("Total Commits", format_number(stats.total_commits), ACCENT_GREEN, 28, 112),
        ("Pull Requests", format_number(stats.total_prs), ACCENT_PINK, 260, 112),
        ("Total Issues", format_number(stats.total_issues), ACCENT_ORANGE, 28, 150),
        ("Followers", format_number(stats.followers), ACCENT_PURPLE, 260, 150),
    ]

    rows = []
    for label, value, color, x, y in metrics:
        rows.append(
            f'  <g transform="translate({x}, {y})">\n'
            f'    <circle cx="6" cy="-4" r="4.5" fill="{color}"/>\n'
            f'    <text x="20" y="0" class="label">{escape(label, quote=True)}</text>\n'
            f'    <text x="195" y="0" class="value" text-anchor="end">{escape(value, quote=True)}</text>\n'
            f"  </g>"
        )

    rows_svg = "\n".join(rows)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="495" height="195" viewBox="0 0 495 195" role="img" aria-labelledby="stats-title stats-desc">
  <title id="stats-title">{title}</title>
  <desc id="stats-desc">Public GitHub statistics for {safe_user}: {stats.public_repos} repos, {stats.total_stars} stars, {stats.total_commits} commits, {stats.total_prs} pull requests, {stats.total_issues} issues, {stats.followers} followers.</desc>
  <style>
    .title {{ font: 700 18px 'Segoe UI', Ubuntu, Sans-Serif; fill: {TITLE_COLOR}; }}
    .label {{ font: 600 13px 'Segoe UI', Ubuntu, Sans-Serif; fill: {TEXT_COLOR}; }}
    .value {{ font: 700 13px 'Segoe UI', Ubuntu, Sans-Serif; fill: {ACCENT_CYAN}; }}
    .footer {{ font: 400 11px 'Segoe UI', Ubuntu, Sans-Serif; fill: {MUTED_COLOR}; }}
  </style>
  <rect x="0.5" y="0.5" rx="8" ry="8" width="494" height="194" fill="{BG_COLOR}" stroke="{BORDER_COLOR}" stroke-width="1"/>
  <text x="25" y="36" class="title">{title}</text>
  <line x1="25" y1="48" x2="470" y2="48" stroke="{BORDER_COLOR}" stroke-width="1"/>
{rows_svg}
  <text x="470" y="180" class="footer" text-anchor="end">Auto-updated via GitHub Actions</text>
</svg>
"""


def render_top_langs_svg(stats: ProfileStats) -> str:
    safe_user = escape(stats.username, quote=True)
    bar_x = 25.0
    bar_width = 445.0

    if not stats.top_languages:
        bar_segments = f'    <rect x="{bar_x:.1f}" y="58" width="{bar_width:.1f}" height="10" fill="{BORDER_COLOR}"/>'
        legend_svg = f'  <text x="25" y="102" class="label">No public language data available yet.</text>'
    else:
        total_pct = sum(lang.percentage for lang in stats.top_languages) or 100.0
        segments = []
        cursor = bar_x
        for idx, lang in enumerate(stats.top_languages):
            if idx == len(stats.top_languages) - 1:
                seg_w = max(0.0, (bar_x + bar_width) - cursor)
            else:
                seg_w = bar_width * (lang.percentage / total_pct)
            segments.append(
                f'    <rect x="{cursor:.2f}" y="58" width="{seg_w:.2f}" height="10" fill="{sanitize_color(lang.color)}"/>'
            )
            cursor += seg_w
        bar_segments = "\n".join(segments)

        legend_items = []
        for idx, lang in enumerate(stats.top_languages):
            col = idx % 2
            row = idx // 2
            lx = 25 + col * 230
            ly = 100 + row * 28
            safe_lang = escape(lang.name, quote=True)
            legend_items.append(
                f'  <g transform="translate({lx}, {ly})">\n'
                f'    <circle cx="5" cy="-4" r="5" fill="{sanitize_color(lang.color)}"/>\n'
                f'    <text x="18" y="0" class="label">{safe_lang}</text>\n'
                f'    <text x="205" y="0" class="pct" text-anchor="end">{lang.percentage:.1f}%</text>\n'
                f"  </g>"
            )
        legend_svg = "\n".join(legend_items)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="495" height="195" viewBox="0 0 495 195" role="img" aria-labelledby="langs-title langs-desc">
  <title id="langs-title">Most Used Languages</title>
  <desc id="langs-desc">Top programming languages across public non-fork repositories for {safe_user}.</desc>
  <defs>
    <clipPath id="progress-clip">
      <rect x="25" y="58" width="445" height="10" rx="5" ry="5"/>
    </clipPath>
  </defs>
  <style>
    .title {{ font: 700 18px 'Segoe UI', Ubuntu, Sans-Serif; fill: {TITLE_COLOR}; }}
    .label {{ font: 600 13px 'Segoe UI', Ubuntu, Sans-Serif; fill: {TEXT_COLOR}; }}
    .pct {{ font: 600 13px 'Segoe UI', Ubuntu, Sans-Serif; fill: {ACCENT_PINK}; }}
    .footer {{ font: 400 11px 'Segoe UI', Ubuntu, Sans-Serif; fill: {MUTED_COLOR}; }}
  </style>
  <rect x="0.5" y="0.5" rx="8" ry="8" width="494" height="194" fill="{BG_COLOR}" stroke="{BORDER_COLOR}" stroke-width="1"/>
  <text x="25" y="36" class="title">Most Used Languages</text>
  <g clip-path="url(#progress-clip)">
{bar_segments}
  </g>
{legend_svg}
  <text x="470" y="180" class="footer" text-anchor="end">Public non-fork repositories</text>
</svg>
"""


def fetch_profile_stats(username: str, token: str) -> ProfileStats:
    validate_username(username)
    profile_data = graphql_request(PROFILE_QUERY, {"login": username}, token)
    user = profile_data.get("user") or {}
    years = ((user.get("contributionsCollection") or {}).get("contributionYears")) or []
    contrib_query = build_yearly_contributions_query(years)
    contributions_data = graphql_request(contrib_query, {"login": username}, token)
    return aggregate_stats(profile_data, contributions_data)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate Dracula GitHub profile SVG cards.")
    parser.add_argument(
        "--username",
        default=os.environ.get("GITHUB_USERNAME", "FreddyRamirez202"),
        help="GitHub username to query (default: $GITHUB_USERNAME or FreddyRamirez202).",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("assets"),
        help="Directory where SVG files will be written (default: assets).",
    )
    parser.add_argument(
        "--from-json",
        type=Path,
        default=None,
        help="Optional local JSON file containing {'profile': ..., 'contributions': ...} for offline rendering.",
    )
    args = parser.parse_args(argv)

    if args.from_json is not None:
        raw = json.loads(args.from_json.read_text(encoding="utf-8"))
        stats = aggregate_stats(raw["profile"], raw["contributions"])
    else:
        token = os.environ.get("GITHUB_TOKEN", "").strip()
        if not token:
            print("Error: GITHUB_TOKEN environment variable is required.", file=sys.stderr)
            return 1
        stats = fetch_profile_stats(args.username, token)

    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "github-stats.svg").write_text(render_stats_svg(stats), encoding="utf-8")
    (args.output_dir / "top-langs.svg").write_text(render_top_langs_svg(stats), encoding="utf-8")
    print(f"Generated SVG cards in {args.output_dir} for {stats.username}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
