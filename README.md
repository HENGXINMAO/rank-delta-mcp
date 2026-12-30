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

## MCP

In an isolated environment run `python -m pip install -r requirements.txt`. Configure your stdio client to launch that interpreter with the absolute path to `server.py`. Call `compare_rankings` with `rows` and `k`. The tool accepts inline data only. Use anonymized IDs when sending inputs to hosted assistants.

中文说明：用同一批标注比较两版检索结果，定位被重复召回挤出前 K 名的文档。命令行可直接进 CI，智能体通过 MCP 调用同一套评分逻辑。
