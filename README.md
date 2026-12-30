# Rank Delta MCP

Did a better average hide a lost document? Compare paired top-k rankings from two RAG pipelines in CI or in an agent session. The CLI needs only Python 3.10+ and never contacts a model.

```sh
python rank_delta.py demo.json -k 2
python -m unittest -v
```

In the demo the trial finds the billing article. Its duplicate policy result also pushes shipping out of the top two. The mean nDCG increases even as the returns query loses a source. Inspect `cases` in descending order of damage to spot that trade-off.

## Input and gates

Each row pairs a unique query ID with nonempty binary relevance judgments and two ordered lists of document IDs. Use exact string IDs. Empty result lists are allowed. Duplicates occupy real display slots and score only on their first occurrence.

```json
[{"id":"q","relevant":["A","B"],"base":["A","B"],"trial":["A","A","B"]}]
```

Reports include mean recall, reciprocal rank and normalized discounted cumulative gain at k, duplicate slots per query, trial minus baseline deltas and lost and gained relevant IDs. Recall uses all judged relevant IDs as denominator. Unjudged items receive zero credit. Compare runs against the same corpus and judgments.

```sh
python rank_delta.py demo.json -k 2 --max-ndcg-drop 0.01 --fail-on-lost
```

Exit 0 passes the chosen gates. Exit 1 reports a regression (expected above). Exit 2 indicates invalid input. The drop limit is absolute on a 0–1 scale.

## Compare public GitHub searches

Use the optional `github_rankings.py` CLI to see whether changing a search query drops a known issue or pull request from the top results. For example, compare title and body searches against [PR #1](https://github.com/HENGXINMAO/rank-delta-mcp/pull/1).

```sh
python github_rankings.py HENGXINMAO/rank-delta-mcp --kind pr --base "Unicode in:title" --trial "Unicode in:body" --relevant 1 -k 5 > rankings.json
python rank_delta.py rankings.json -k 5 --fail-on-lost
```

Use `--kind issue` (default) or `--kind pr`. Supply one or more relevant numbers from that repository, such as `--relevant 12 34`. Keep the same `-k` (1–100) for both commands. Record the JSON for reproducible scoring as live rankings can change.

Only the capture command sends the repository, search terms, item type and result limit to the [GitHub Search API](https://docs.github.com/en/rest/search/search#search-issues-and-pull-requests). It uses public, unauthenticated requests. Keep private information out of queries. Relevance labels stay local. A failed or incomplete search exits with code 2 and produces no fixture. Check that capture succeeded before scoring.

## MCP

In an isolated environment run `python -m pip install -r requirements.txt`. Configure your stdio client to launch that interpreter with the absolute path to `server.py`. Call `compare_rankings` with `rows` and `k`. The tool accepts inline data only. Use anonymized IDs when sending inputs to hosted assistants.

中文说明：用同一批标注比较两版检索结果，定位被重复召回挤出前 K 名的文档。命令行可直接进 CI，智能体通过 MCP 调用同一套评分逻辑。
