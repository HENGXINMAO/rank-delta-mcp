import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit

import github_rankings
from rank_delta import compare


def response(*numbers, incomplete=False, repo="Org/Repo", pr=False):
    items = [
        {"number": n, "repository_url": f"https://api.github.com/repos/{repo}"}
        for n in numbers
    ]
    if pr:
        for item in items:
            item["pull_request"] = {}
    return io.StringIO(json.dumps({"incomplete_results": incomplete, "items": items}))


class GitHubRankingsTest(unittest.TestCase):
    args = ("org/repo", "--base", "C++", "--trial", "CLI", "--relevant", "9", "-k", "2")

    def setUp(self):
        mock = patch.object(github_rankings, "urlopen")
        self.open = mock.start()
        self.addCleanup(mock.stop)

    def run_cli(self, *extra):
        with redirect_stdout(io.StringIO()) as out:
            github_rankings.main(self.args + extra)
        return json.loads(out.getvalue())

    def assert_invalid(self, *extra):
        with (
            redirect_stdout(io.StringIO()) as out,
            redirect_stderr(io.StringIO()),
            self.assertRaises(SystemExit) as err,
        ):
            github_rankings.main(self.args + extra)
        self.assertEqual(err.exception.code, 2)
        self.assertEqual(out.getvalue(), "")

    def test_preserves_order_and_round_trips_through_scorer(self):
        self.open.side_effect = [response(9, 2), response()]
        rows = self.run_cli()
        self.assertEqual(rows[0]["base"], ["9", "2"])
        self.assertEqual(compare(rows, 2)["cases"][0]["lost"], ["9"])
        url = self.open.call_args_list[0].args[0].full_url
        self.assertEqual(
            parse_qs(urlsplit(url).query),
            {
                "q": ["repo:org/repo is:issue C++"],
                "per_page": ["2"],
            },
        )

    def test_identical_pr_queries_share_one_snapshot(self):
        self.open.return_value = response(9, pr=True)
        rows = self.run_cli("--kind", "pr", "--trial", "C++")
        self.open.assert_called_once()
        self.assertEqual(rows[0]["base"], rows[0]["trial"])

    def test_partial_failure_never_prints_a_fixture(self):
        for bad in (
            response(incomplete=True),
            io.StringIO('{"incomplete_results":false,"items":null}'),
            response(9, repo="org/other"),
            response(9, pr=True),
            response(0),
            io.StringIO("bad JSON"),
            HTTPError("url", 429, "limited", {}, None),
        ):
            with self.subTest(bad=bad):
                self.open.side_effect = [response(9), bad]
                self.assert_invalid()

    def test_bad_inputs_do_not_send_requests(self):
        for extra in (("-k", "101"), ("--relevant", "0"), ("--base", " ")):
            self.assert_invalid(*extra)
        self.open.assert_not_called()
