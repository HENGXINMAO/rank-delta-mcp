"""Save two public GitHub issue or PR searches as a Rank Delta fixture."""

import argparse
import json
import re
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

API = "https://api.github.com"


def search(repo, kind, terms, k):
    query = f"repo:{repo} is:{kind} {terms}"
    url = API + "/search/issues?" + urlencode({"q": query, "per_page": k})
    request = Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "rank-delta-mcp",
        },
    )
    with urlopen(request, timeout=15) as response:
        data = json.load(response)

    if not isinstance(data, dict) or data.get("incomplete_results") is not False:
        raise ValueError("GitHub returned incomplete search results")
    items = data.get("items")
    if not isinstance(items, list):
        raise TypeError("expected a GitHub search result list")
    numbers = []
    for item in items:
        if not isinstance(item, dict):
            raise TypeError("expected a GitHub search item")
        number = item.get("number")
        if type(number) is not int or number < 1:
            raise ValueError("invalid issue or pull request number")
        if str(item.get("repository_url")).lower() != f"{API}/repos/{repo}".lower() or (
            "pull_request" in item
        ) != (kind == "pr"):
            raise ValueError("result outside the requested repository or item type")
        numbers.append(str(number))
    return numbers


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", help="public owner/repository")
    parser.add_argument("--kind", choices=("issue", "pr"), default="issue")
    parser.add_argument("--base", required=True, help="baseline search terms")
    parser.add_argument("--trial", required=True, help="candidate search terms")
    parser.add_argument(
        "--relevant",
        type=int,
        nargs="+",
        required=True,
        help="known relevant issue or PR numbers",
    )
    parser.add_argument("-k", type=int, default=5, help="results to fetch (1-100)")
    args = parser.parse_args(argv)
    if not re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9_.-]+", args.repo):
        parser.error("expected owner/repository")
    if not 1 <= args.k <= 100 or min(args.relevant) < 1:
        parser.error("k must be 1-100 and relevant numbers must be positive")
    base, trial = args.base.strip(), args.trial.strip()
    if not base or not trial:
        parser.error("both searches need terms")

    try:
        first = search(args.repo, args.kind, base, args.k)
        second = first if trial == base else search(args.repo, args.kind, trial, args.k)
    except HTTPError as exc:
        parser.error(
            f"GitHub search returned HTTP {exc.code}. Check the query and rate limits."
        )
    except (ValueError, TypeError, OSError) as exc:
        parser.error(str(exc))

    row = {
        "id": f"{args.repo}:{args.kind}",
        "relevant": [str(n) for n in args.relevant],
        "base": first,
        "trial": second,
    }
    print(json.dumps([row], indent=2))


if __name__ == "__main__":
    main()
