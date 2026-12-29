import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock
import xml.etree.ElementTree as ET

from scripts.generate_stats import (
    LanguageStat,
    ProfileStats,
    aggregate_stats,
    build_yearly_contributions_query,
    format_number,
    main,
    render_stats_svg,
    render_top_langs_svg,
    sanitize_color,
    validate_username,
)


class GenerateStatsTest(unittest.TestCase):
    def test_validate_username(self) -> None:
        self.assertEqual(validate_username("FreddyRamirez202"), "FreddyRamirez202")
        self.assertEqual(validate_username("a-b-c"), "a-b-c")
        for bad in ["", "-leading", "trailing-", "has space", "bad/user", "x" * 40]:
            with self.assertRaises(ValueError):
                validate_username(bad)

    def test_sanitize_color(self) -> None:
        self.assertEqual(sanitize_color("#3572A5"), "#3572A5")
        self.assertEqual(sanitize_color("red"), "#8be9fd")
        self.assertEqual(sanitize_color("#12345; fill:url(x)"), "#8be9fd")
        self.assertEqual(sanitize_color(None), "#8be9fd")

    def test_format_number(self) -> None:
        self.assertEqual(format_number(0), "0")
        self.assertEqual(format_number(1234), "1,234")
        self.assertEqual(format_number(12500), "12.5k")
        self.assertEqual(format_number(2_500_000), "2.5M")

    def test_build_yearly_contributions_query(self) -> None:
        q = build_yearly_contributions_query([2025, 2024, 2025])
        self.assertIn("y_2024: contributionsCollection", q)
        self.assertIn("y_2025: contributionsCollection", q)
        empty_q = build_yearly_contributions_query([])
        self.assertIn("y_default: contributionsCollection", empty_q)

    def test_aggregate_and_render_valid_xml(self) -> None:
        profile_data = {
            "user": {
                "login": "FreddyRamirez202",
                "followers": {"totalCount": 7},
                "allPublicRepos": {"totalCount": 6},
                "ownedRepos": {
                    "nodes": [
                        {
                            "name": "repo-a",
                            "stargazerCount": 3,
                            "languages": {
                                "edges": [
                                    {"size": 700, "node": {"name": "Python", "color": "#3572A5"}},
                                    {"size": 300, "node": {"name": "Kotlin", "color": "#A97BFF"}},
                                ]
                            },
                        },
                        {
                            "name": "repo-b",
                            "stargazerCount": 2,
                            "languages": {
                                "edges": [
                                    {"size": 500, "node": {"name": "Python", "color": "#3572A5"}},
                                ]
                            },
                        },
                    ]
                },
            }
        }
        contrib_data = {
            "user": {
                "y_2024": {
                    "totalCommitContributions": 20,
                    "totalPullRequestContributions": 2,
                    "totalIssueContributions": 1,
                },
                "y_2025": {
                    "totalCommitContributions": 15,
                    "totalPullRequestContributions": 3,
                    "totalIssueContributions": 4,
                },
            }
        }

        stats = aggregate_stats(profile_data, contrib_data)
        self.assertEqual(stats.public_repos, 6)
        self.assertEqual(stats.total_stars, 5)
        self.assertEqual(stats.total_commits, 35)
        self.assertEqual(stats.total_prs, 5)
        self.assertEqual(stats.total_issues, 5)
        self.assertEqual(stats.followers, 7)
        self.assertEqual(stats.top_languages[0].name, "Python")
        self.assertEqual(stats.top_languages[0].percentage, 80.0)
        self.assertEqual(stats.top_languages[1].name, "Kotlin")
        self.assertEqual(stats.top_languages[1].percentage, 20.0)

        stats_svg = render_stats_svg(stats)
        langs_svg = render_top_langs_svg(stats)
        ET.fromstring(stats_svg)
        ET.fromstring(langs_svg)
        self.assertIn("FreddyRamirez202", stats_svg)
        self.assertIn("Python", langs_svg)
        self.assertIn("80.0%", langs_svg)

    def test_null_graphql_fields_and_language_truncation(self) -> None:
        edges = [
            {"size": 100 * (8 - i), "node": {"name": f"Lang{i}", "color": "#3572A5"}}
            for i in range(8)
        ]
        profile_data = {
            "user": {
                "login": "FreddyRamirez202",
                "followers": None,
                "allPublicRepos": None,
                "ownedRepos": {
                    "nodes": [
                        None,
                        {"name": "empty", "stargazerCount": None, "languages": None},
                        {"name": "many", "stargazerCount": 1, "languages": {"edges": edges}},
                    ]
                },
            }
        }
        contrib_data = {"user": None}

        stats = aggregate_stats(profile_data, contrib_data, max_languages=6)
        self.assertEqual(stats.public_repos, 0)
        self.assertEqual(stats.followers, 0)
        self.assertEqual(stats.total_stars, 1)
        self.assertEqual(stats.total_commits, 0)
        self.assertEqual(len(stats.top_languages), 6)
        self.assertEqual(stats.top_languages[0].name, "Lang0")

    def test_xml_escaping_and_empty_languages(self) -> None:
        stats = ProfileStats(
            username="FreddyRamirez202",
            public_repos=0,
            total_stars=0,
            total_commits=0,
            total_prs=0,
            total_issues=0,
            followers=0,
            top_languages=(
                LanguageStat(name="C++ & <C>", color="javascript:alert(1)", size=10, percentage=100.0),
            ),
        )
        langs_svg = render_top_langs_svg(stats)
        ET.fromstring(langs_svg)
        self.assertIn("C++ &amp; &lt;C&gt;", langs_svg)
        self.assertNotIn("javascript:", langs_svg)

        empty_stats = ProfileStats(
            username="FreddyRamirez202",
            public_repos=0,
            total_stars=0,
            total_commits=0,
            total_prs=0,
            total_issues=0,
            followers=0,
            top_languages=(),
        )
        empty_svg = render_top_langs_svg(empty_stats)
        ET.fromstring(empty_svg)
        self.assertIn("No public language data available yet.", empty_svg)

    def test_cli_offline_from_json_and_missing_token(self) -> None:
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(main([]), 1)

        sample = {
            "profile": {
                "user": {
                    "login": "FreddyRamirez202",
                    "followers": {"totalCount": 1},
                    "allPublicRepos": {"totalCount": 2},
                    "ownedRepos": {"nodes": []},
                }
            },
            "contributions": {"user": {}},
        }
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            data_file = tmp_path / "data.json"
            out_dir = tmp_path / "assets"
            data_file.write_text(json.dumps(sample), encoding="utf-8")
            rc = main(["--from-json", str(data_file), "--output-dir", str(out_dir)])
            self.assertEqual(rc, 0)
            ET.fromstring((out_dir / "github-stats.svg").read_text(encoding="utf-8"))
            ET.fromstring((out_dir / "top-langs.svg").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
