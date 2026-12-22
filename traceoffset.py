"""Recover feasible clock corrections from one-way message observations."""

import argparse
import json
from math import inf
from pathlib import Path


def closure(hosts, edges):
      # d[a][b] bounds correction[b] - correction[a] from above.
      d = {a: {b: 0 if a == b else inf for b in hosts} for a in hosts}
      for _, a, b, low, high in edges:
                d[a][b] = min(d[a][b], high)
                d[b][a] = min(d[b][a], -low)
            for k in hosts:
                      for a in hosts:
                                    if d[a][k] == inf:
                                                      continue
                                                  for b in hosts:
                                                                    d[a][b] = min(d[a][b], d[a][k] + d[k][b])
                                                            if any(d[h][h] < 0 for h in hosts):
                                                                          return None
                                                                  return d


def analyze(data, threshold=20):
      if not isinstance(data, dict) or set(data) != {"reference", "messages"}:
                raise ValueError("Expected reference and messages")
            ref, rows = data["reference"], data["messages"]
    if not isinstance(ref, str) or not ref.strip():
              raise ValueError("Missing reference host")
          if not isinstance(rows, list) or not 1 <= len(rows) <= 200:
                    raise ValueError("Expected 1 to 200 messages")
                if type(threshold) is not int or threshold < 0:
                          raise ValueError("Invalid delay threshold")
                      hosts, edges, ids = set(), [], set()
    for i, row in enumerate(rows):
              if not isinstance(row, list) or len(row) != 7:
                            raise ValueError(f"Invalid message at index {i}")
                        key, a, b, sent, received, low, high = row
        if not all(isinstance(x, str) and x.strip() for x in (key, a, b)):
                      raise ValueError(f"Invalid identifier at index {i}")
                  if key in ids:
                                raise ValueError(f"Duplicate message: {key}")
                            ids.add(key)
        if not all(type(x) is int for x in row[3:]) or not 0 <= low <= high:
                      raise ValueError(f"Invalid timing for {key}")
                  hosts.update((a, b))
        delta = received - sent
        edges.append((key, a, b, low - delta, high - delta))

    if ref not in hosts or len(hosts) > 40:
              raise ValueError("Reference must appear in the trace; maximum 40 hosts")
    hosts = sorted(hosts)
    d = closure(hosts, edges)
    if d is None:
              # Drop a message only if the remaining evidence still contradicts itself.
              core = edges.copy()
        for edge in edges:
                      trial = [item for item in core if item != edge]
                      if closure(hosts, trial) is None:
                                        core = trial
                                return {"status": "inconsistent", "conflict": [e[0] for e in core]}

    offsets = {h: None if d[ref][h] == inf else [-d[h][ref], d[ref][h]]
                              for h in hosts}
    links = []
    for key, a, b, sent, received, *_ in rows:
              delta = received - sent
        low, high = delta - d[b][a], delta + d[a][b]
        label = "slow" if low >= threshold else "normal" if high < threshold else "uncertain"
        links.append(dict(id=key, source=a, target=b, delay_ms=[low, high], verdict=label))
    links.sort(key=lambda link: -link["delay_ms"][0])
    return dict(status="consistent", correction_ms=offsets, threshold_ms=threshold, links=links)


def main():
      parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=Path)
    parser.add_argument("--threshold", type=int, default=20, help="Slow delay in ms (inclusive)")
    args = parser.parse_args()
    try:
              result = analyze(json.loads(args.trace.read_text(encoding="utf8")), args.threshold)
except (OSError, ValueError, RecursionError) as exc:
          parser.error(str(exc))
      print(json.dumps(result, indent=2))
    return int(result["status"] == "inconsistent")


if __name__ == "__main__":
      raise SystemExit(main())
  
