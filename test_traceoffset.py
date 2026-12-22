import json
import random
import unittest
from itertools import product
from pathlib import Path

from traceoffset import analyze


class TraceTests(unittest.TestCase):
      def setUp(self):
                self.data = json.loads(Path(__file__).with_name("incident.json").read_text())

      def test_bounds_and_threshold(self):
                for threshold, verdict in [(36, "slow"), (38, "uncertain"), (41, "normal")]:
                              result = analyze(self.data, threshold)
                              first = result["links"][0]
                              self.assertEqual(first["delay_ms"], [36, 40])
                              self.assertEqual(first["verdict"], verdict)

            def test_conflict(self):
                      self.data["messages"].append(["bad", "gateway", "search", 0, 0, 0, 0])
                      self.assertEqual(analyze(self.data)["conflict"], ["probe", "bad"])

    def test_unanchored_pair(self):
              self.data["messages"].append(["remote", "x", "y", 2, 0, 5, 7])
              result = analyze(self.data)
              self.assertIsNone(result["correction_ms"]["x"])
              self.assertEqual(next(x for x in result["links"] if x["id"] == "remote")["delay_ms"], [5, 7])

    def test_bad_input(self):
              for row in [[], ["probe", "a", "b", 0, 1, 0, 2], ["x", "a", "b", 0, 1, 2, 1]]:
                            with self.assertRaises(ValueError):
                                              analyze(dict(self.data, messages=self.data["messages"] + [row]))

                    def test_against_enumeration(self):
                              rng = random.Random(18)
                              for _ in range(200):
                                            delta = rng.randint(-10, 10)
                                            rows = [["p", "a", "b", 0, 3, 0, 6], ["q", "a", "c", 0, 3, 0, 6],
                                                                        ["r", "b", "c", 0, delta, 1, 4]]
                                            result = analyze({"reference": "a", "messages": rows})
                                            possible = [delta + c - b for b, c in product(range(-3, 4), repeat=2)
                                                                                if 1 <= delta + c - b <= 4]
                                            if not possible:
                                                              self.assertEqual(result["status"], "inconsistent")
else:
                links = {x["id"]: x["delay_ms"] for x in result["links"]}
                  self.assertEqual(links["r"], [min(possible), max(possible)])
