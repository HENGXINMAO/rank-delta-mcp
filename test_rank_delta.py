import io
import unittest
from contextlib import redirect_stdout

from rank_delta import compare, main


def pair(**changes):
    return dict(
        {
            "id": "q",
            "relevant": ["a", "b"],
            "base": ["a", "b"],
            "trial": ["b", "b", "a"],
        },
        **changes,
    )


class CompareTest(unittest.TestCase):
    def test_duplicate_consumes_rank(self):
        case = compare([pair()], 2)["cases"][0]
        self.assertEqual(case["lost"], ["a"])
        self.assertEqual(case["trial"]["recall"], 0.5)
        self.assertEqual(case["trial"]["duplicates"], 1)
        self.assertAlmostEqual(case["trial"]["ndcg"], 0.6131471928)

    def test_swapped_relevant_doc(self):
        c = compare([pair()], 1)["cases"][0]
        self.assertEqual(c["delta"]["ndcg"], 0)
        self.assertEqual((c["lost"], c["gained"]), (["a"], ["b"]))

    def test_worst_query_first(self):
        r = compare([pair(id="ok", trial=["a", "b"]), pair(trial=[])])
        self.assertEqual(r["cases"][0]["id"], "q")
        self.assertEqual(r["metrics"]["mrr"]["delta"], -0.5)

    def test_invalid(self):
        for rows in [
            [],
            [pair(), pair()],
            [pair(relevant=[])],
            [pair(base="ab")],
            [pair(trial=[1])],
        ]:
            with self.assertRaises(ValueError):
                compare(rows)
        with self.assertRaises(ValueError):
            compare([pair()], 0)

    def test_gate(self):
        with redirect_stdout(io.StringIO()):
            self.assertEqual(main(["demo.json", "-k", "2"]), 0)
            self.assertEqual(main(["demo.json", "-k", "2", "--fail-on-lost"]), 1)
            self.assertEqual(main(["demo.json", "-k", "1", "--max-ndcg-drop", "0"]), 0)
