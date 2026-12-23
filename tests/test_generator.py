"""Offline tests; synthetic API fixtures are never written to the delivered dashboard."""
import contextlib
import io
import json
import os
import re
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import generate_dashboard as gen

NOW = datetime(2026, 12, 22, 12, 0, tzinfo=timezone.utc)
NS = {"s": "http://www.w3.org/2000/svg"}


def fixture(query, variables, token):
    if query == gen.PROFILE_QUERY:
        first, _ = gen.window(NOW)
        days = [{"date": (first + timedelta(days=i)).isoformat(),
                 "contributionCount": i % 5,
                 "contributionLevel": tuple(gen.LEVELS)[i % 5]} for i in range(365)]
        return {"user": {"login": "Atharvatelkar", "followers": {"totalCount": 17},
                         "contributionsCollection": {
                             "totalCommitContributions": 234,
                             "totalPullRequestContributions": 12,
                             "contributionCalendar": {"totalContributions": 730,
                                                      "weeks": [{"contributionDays": days[i:i+7]} for i in range(0, 365, 7)]}}}}
    cursor = variables["cursor"]
    counts = [2, 3] if cursor is None else [5]
    return {"user": {"repositories": {"totalCount": 3,
              "nodes": [{"stargazerCount": v} for v in counts],
              "pageInfo": {"hasNextPage": cursor is None, "endCursor": "next" if cursor is None else None}}}}


class GeneratorTests(unittest.TestCase):
    def test_full_api_collection_and_pagination(self):
        calls = []

        def api(query, variables, token):
            calls.append((query, variables, token))
            return fixture(query, variables, token)
        data = gen.collect("Atharvatelkar", "test-token-not-real", NOW, api)
        self.assertEqual(data["values"], [3, 10, 17, 730, 234, 12])
        self.assertEqual(len(data["days"]), 365)
        self.assertEqual(len(calls), 3)
        self.assertEqual(calls[-1][1]["cursor"], "next")
        self.assertEqual(calls[0][1]["from"], "2025-12-23T00:00:00+00:00")

    def test_render_has_exactly_365_actual_cells(self):
        svg = gen.render(gen.collect("Atharvatelkar", "synthetic", NOW, fixture))
        root = ET.fromstring(svg)
        tiles = root.findall(".//s:rect/s:title", NS)
        self.assertEqual(len(tiles), 365)
        self.assertEqual(tiles[0].text, "2025-12-23: 0 contributions")
        self.assertEqual(tiles[-1].text, "2026-12-22: 4 contributions")
        self.assertIn(">730<", svg)
        self.assertNotIn("synthetic", svg)

    def test_placeholder_has_no_fake_heatmap_or_metrics(self):
        svg = gen.render()
        root = ET.fromstring(svg)
        self.assertEqual(root.findall(".//s:rect/s:title", NS), [])
        self.assertEqual(svg.count(">—<"), 6)
        self.assertIn("Awaiting first refresh", svg)

    def test_partial_calendar_rejected(self):
        def partial(query, variables, token):
            data = fixture(query, variables, token)
            if query == gen.PROFILE_QUERY:
                data["user"]["contributionsCollection"]["contributionCalendar"]["weeks"].pop()
            return data
        with self.assertRaises(gen.ApiError):
            gen.collect("Atharvatelkar", "test", NOW, partial)

    def test_invalid_cursor_rejected(self):
        def loop(query, variables, token):
            data = fixture(query, variables, token)
            if query == gen.REPOS_QUERY:
                data["user"]["repositories"]["pageInfo"] = {"hasNextPage": True, "endCursor": "next"}
            return data
        with self.assertRaises(gen.ApiError):
            gen.collect("Atharvatelkar", "test", NOW, loop)

    def test_http_request_contract(self):
        with patch.object(gen, "urlopen") as opener:
            opener.return_value.__enter__.return_value = io.BytesIO(b'{"data":{"user":{"login":"Atharvatelkar"}}}')
            result = gen.request(gen.PROFILE_QUERY, {"login": "Atharvatelkar"}, "dummy-test-token")
            req = opener.call_args.args[0]
            self.assertEqual(req.full_url, "https://api.github.com/graphql")
            self.assertEqual(req.get_method(), "POST")
            self.assertEqual(req.get_header("Authorization"), "Bearer dummy-test-token")
            self.assertEqual(json.loads(req.data)["variables"]["login"], "Atharvatelkar")
            self.assertEqual(result["user"]["login"], "Atharvatelkar")

    def test_graphql_errors_do_not_expose_raw_body(self):
        with patch.object(gen, "urlopen") as opener:
            opener.return_value.__enter__.return_value = io.BytesIO(b'{"data":{},"errors":[{"message":"SENSITIVE_TEST_TEXT"}]}')
            with self.assertRaises(gen.ApiError) as error:
                gen.request(gen.PROFILE_QUERY, {}, "dummy")
            self.assertNotIn("SENSITIVE_TEST_TEXT", str(error.exception))

    def test_failed_refresh_preserves_existing_svg(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "dashboard.svg"
            path.write_text("previous valid contents")
            stderr = io.StringIO()
            with patch.object(sys, "argv", ["generator", "--output", str(path)]), \
                 patch.dict(os.environ, {"PROFILE_READ_TOKEN": "dummy-test-token"}), \
                 patch.object(gen, "collect", side_effect=gen.ApiError("dummy-test-token")), \
                 contextlib.redirect_stderr(stderr):
                self.assertEqual(gen.main(), 1)
            self.assertEqual(path.read_text(), "previous valid contents")
            self.assertNotIn("dummy-test-token", stderr.getvalue())

    def test_successful_cli_refresh_writes_valid_svg(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "dashboard.svg"
            sample = gen.collect("Atharvatelkar", "test", NOW, fixture)
            with patch.object(sys, "argv", ["generator", "--output", str(path)]), \
                 patch.dict(os.environ, {"PROFILE_READ_TOKEN": "dummy-test-token"}), \
                 patch.object(gen, "collect", return_value=sample):
                self.assertEqual(gen.main(), 0)
            self.assertEqual(len(ET.parse(path).getroot().findall(".//s:rect/s:title", NS)), 365)
            self.assertFalse(path.with_suffix(".svg.tmp").exists())

    def test_motion_survives_api_refresh_without_altering_cells(self):
        root = ET.fromstring(gen.render(gen.collect("Atharvatelkar", "test", NOW, fixture)))
        animations = root.findall(".//s:animate", NS)
        self.assertGreaterEqual(len(animations), 9)
        self.assertTrue(any(a.get("dur") == "12s" for a in animations))
        self.assertEqual(len(root.findall(".//s:rect/s:title", NS)), 365)
        for p in (ROOT / "assets").glob("*.svg"):
            self.assertTrue(ET.parse(p).getroot().findall(".//s:animate", NS))

    def test_all_project_assets_and_dashboard_are_valid_xml(self):
        assets = list((ROOT / "assets").glob("*.svg"))
        self.assertEqual({p.stem for p in assets}, {
            "medpath", "nirmaan-iq", "trilink", "swiggy-campus", "mock-tests", "universities"})
        for asset in [*(ROOT / "assets").rglob("*.svg"), ROOT / "generated/profile-dashboard.svg"]:
            self.assertEqual(ET.parse(asset).getroot().tag, "{http://www.w3.org/2000/svg}svg")
            self.assertNotIn("<script", asset.read_text(encoding="utf-8"))

    def test_skills_have_distinct_labelled_icons(self):
        cards = list((ROOT / "assets/skills").glob("*.svg"))
        self.assertEqual(len(cards), 6)
        names = set()
        for card in cards:
            icons = ET.parse(card).findall(".//s:g/s:g", NS)
            self.assertEqual(len(icons), 5)
            for icon in icons:
                self.assertTrue(icon.find("s:path", NS).get("d"))
                self.assertTrue(icon.findtext("s:text", namespaces=NS))
                names.add(icon.findtext("s:title", namespaces=NS))
        self.assertEqual(len(names), 30)

    def test_readme_references_all_local_artwork(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        sources = set(re.findall(r'(?:src|srcset)="([^"]+)"', readme))
        assets = {p.relative_to(ROOT).as_posix() for p in (ROOT / "assets").rglob("*") if p.is_file()}
        self.assertEqual(sources, assets | {"generated/profile-dashboard.svg"})
        self.assertIn("prefers-reduced-motion: reduce", readme)


if __name__ == "__main__":
    unittest.main()
