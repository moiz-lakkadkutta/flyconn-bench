"""Pick and describe the rounds of Name That Neuron (design: docs/name-that-neuron.md)."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, cast

import numpy as np
import pandas as pd
import scipy.sparse as sp

from flyconn_bench.matching import SideMatcher

MIN_SYNAPSES = 300
RARE_SHARE = 0.02
CLEAR = 0.02
"""A clue favours one type over another if its share is closer by this much."""


CATCH_ALL = re.compile(r"unclear|xx|,|^$", re.IGNORECASE)
"""Labels that are not one cell type: placeholders such as SNppxx, and lists of names."""
EASY = 3
FAIR_MISSES = 2 / 3


def testable(matches: pd.DataFrame) -> pd.DataFrame:
    """Neurons with enough wiring to judge: named partners and at least MIN_SYNAPSES."""
    keep = matches["has_partners"] & (matches["synapses"] >= MIN_SYNAPSES)
    return cast("pd.DataFrame", matches[keep])


def _mean_rows(x: sp.csr_matrix) -> np.ndarray:
    return np.asarray(x.mean(axis=0), dtype=float).ravel()


class RoundBuilder:
    def __init__(self, matcher: SideMatcher) -> None:
        self.m = matcher
        a = matcher.atlas
        self.vocab: list[str] = [str(v) for v in a.vocab.tolist()]
        self.width = len(self.vocab)
        self.catch_all = np.array([bool(CATCH_ALL.search(v)) for v in self.vocab])
        # In how many reference types does each partner column carry a real share?
        means = sp.csr_matrix(sp.diags(1.0 / a.n_members) @ a.sums)
        self.common = np.bincount(means.indices[means.data > RARE_SHARE], minlength=2 * self.width)

    def _shares(self, cell_type: str) -> tuple[np.ndarray, float]:
        a = self.m.atlas
        rows = np.flatnonzero(a.labels[a.member_codes] == cell_type)
        c = a.member_counts.rows(rows)
        size = np.asarray(c.out.sum(axis=1) + c.inn.sum(axis=1)).mean()
        return _mean_rows(c.profiles()), float(size)

    def describe(self, row: dict[str, Any], rng: np.random.Generator) -> dict[str, Any]:
        label, best = str(row["cell_type"]), str(row["best_type"])
        others = [t for t in row["candidates"] if t != label and not CATCH_ALL.search(t)]
        others = list(dict.fromkeys([best, *others]) if best != label else others)[:3]
        lineup = [str(t) for t in rng.permutation([label, *others])]
        own = self.m.counts.rows(np.array([row["row"]]))
        x = _mean_rows(own.profiles())
        suspects = [self._shares(t) for t in lineup]
        hidden = np.isin(self.vocab, lineup) | self.catch_all
        x_open = np.where(np.concatenate([hidden, hidden]), 0.0, x)

        def clue(kind: str, col: int) -> dict[str, Any]:
            return {
                "kind": kind,
                "way": "out" if col < self.width else "in",
                "partner": self.vocab[col % self.width],
                "x": round(float(x[col]), 4),
                "s": [round(float(s[col]), 4) for s, _ in suspects],
            }

        def top(lo: int, hi: int, n: int) -> list[int]:
            order = np.argsort(-x_open[lo:hi], kind="stable")[:n] + lo
            return [int(c) for c in order if x_open[c] > 0]

        out, inn = top(0, self.width, 3), top(self.width, 2 * self.width, 3)
        pool = [c for c in np.flatnonzero(x_open >= RARE_SHARE).tolist() if c not in {*out, *inn}]
        rare = sorted(pool, key=lambda c: (self.common[c], -x_open[c]))[:2]
        clues = [
            *(clue("out", c) for c in out),
            *(clue("in", c) for c in inn),
            *(clue("rare", c) for c in rare),
        ]
        return {
            "neuron_id": int(row["neuron_id"]),
            "label": lineup.index(label),
            "computer": lineup.index(best),
            "rank": int(row["label_rank"]),
            "lineup": lineup,
            "clues": clues,
            "size": {"x": int(row["synapses"]), "s": [round(z) for _, z in suspects]},
        }


def evidence(r: dict[str, Any], other: int) -> tuple[bool, bool]:
    """(any clue, the partner clues together) sit closer to the recorded type than ``other``."""
    a = r["label"]
    edge = [abs(c["x"] - c["s"][other]) - abs(c["x"] - c["s"][a]) for c in r["clues"]]
    x, s = r["size"]["x"], r["size"]["s"]
    size = abs(np.log(x / s[other])) - abs(np.log(x / s[a])) > 0.2
    return bool(size or max(edge) > CLEAR), sum(edge) > CLEAR


def first_clue_settles(r: dict[str, Any]) -> bool:
    """Is the free clue clearly closer to the recorded type than to every other suspect?"""
    c = r["clues"][0]
    d = [abs(c["x"] - v) for v in c["s"]]
    own = d.pop(r["label"])
    return own + CLEAR < min(d)


def build_rounds(
    matcher: SideMatcher, matches: pd.DataFrame, n: int = 30, seed: int = 20261223
) -> dict[str, Any]:
    """Half computer hits, half misses; at most one neuron per type, in random order.

    Hits: all but EASY need more than the free clue. Misses: every one has some clue that
    favours the recorded type, and in FAIR_MISSES of them the partner clues do so together.
    """
    side = {"left": "right", "right": "left"}[matcher.reference_side]
    t = testable(matches)
    t = cast("pd.DataFrame", t[t["side"] == side])
    hit = t["best_type"] == t["cell_type"]
    rng = np.random.default_rng(seed)
    builder = RoundBuilder(matcher)
    one = t.sample(frac=1.0, random_state=seed).drop_duplicates(subset=["cell_type"])
    want = {"easy": min(EASY, n // 2), "hard": 0, "fair": 0, "open": 0}
    want["hard"] = n - n // 2 - want["easy"]
    want["fair"] = round(n // 2 * FAIR_MISSES)
    want["open"] = n // 2 - want["fair"]
    got: dict[str, list[dict[str, Any]]] = {k: [] for k in want}
    records: list[dict[str, Any]] = one.to_dict("records")  # pyright: ignore[reportAssignmentType]
    for row in records:
        if all(len(got[k]) == want[k] for k in want):
            break
        label, best = str(row["cell_type"]), str(row["best_type"])
        if CATCH_ALL.search(label) or CATCH_ALL.search(best):
            continue
        # A miss must not be caused only by blanking the cell's own type as a partner.
        if label != best and row["best_type_unblanked"] == label:
            continue
        kinds = ("easy", "hard") if label == best else ("fair", "open")
        if all(len(got[k]) == want[k] for k in kinds):
            continue
        r = builder.describe(row, rng)
        if len(r["lineup"]) < 4 or len(r["clues"]) < 6:
            continue
        if label == best:
            kind = "easy" if first_clue_settles(r) else "hard"
        else:
            some, together = evidence(r, r["computer"])
            if not some:
                continue
            kind = "fair" if together else "open"
        if len(got[kind]) < want[kind]:
            got[kind].append({"kind": kind, **r})
    return {
        "dataset": "malecns@1.0",
        "seed": seed,
        "tested": len(t),
        "agree": int(np.count_nonzero(hit)),
        "types": len(matcher.atlas.labels),
        "min_synapses": MIN_SYNAPSES,
        "counts": {k: len(v) for k, v in got.items()},
        "rounds": [r for v in got.values() for r in v],
    }


def write_game(rounds: dict[str, Any], folder: Path) -> Path:
    """Save the rounds and inline them into the page template."""
    (folder / "data").mkdir(parents=True, exist_ok=True)
    blob = json.dumps(rounds, separators=(",", ":"))
    (folder / "data" / "rounds.json").write_text(json.dumps(rounds, indent=1) + "\n")
    page = (folder / "template.html").read_text()
    fonts = folder / "fonts.css"
    page = page.replace("/*FONTS*/", fonts.read_text() if fonts.exists() else "")
    out = folder / "index.html"
    out.write_text(page.replace("/*DATA*/", blob.replace("</", "<\\/")))
    return out
