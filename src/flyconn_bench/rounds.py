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
MARGIN = 0.1
"""Feather lengths by which the recorded type must beat every other suspect."""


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

        # A feather no suspect has cannot tell them apart.
        x_open = np.where(np.max([s for s, _ in suspects], axis=0) >= 0.0001, x_open, 0.0)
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


def fit(r: dict[str, Any], n: int | None = None) -> list[float]:
    """How far each suspect is from the mystery cell, as drawn: summed differences in feather
    length over the first ``n`` clues, each feather scaled to the biggest share among the five."""
    return [
        sum(abs(c["x"] - c["s"][j]) / max(c["x"], *c["s"]) for c in r["clues"][:n])
        for j in range(len(r["lineup"]))
    ]


def fair(r: dict[str, Any]) -> bool:
    """With every feather open, the recorded type is clearly the closest suspect."""
    d = fit(r)
    own = d.pop(r["label"])
    return own + MARGIN < min(d)


def good_opener(r: dict[str, Any]) -> bool:
    """On the free clue all four shapes are visible, clearly differ, and the twin is closest."""
    c, d = r["clues"][0], fit(r, 1)
    drawn = [v / max(c["x"], *c["s"]) for v in c["s"]]
    own = d.pop(r["label"])
    return min(drawn) >= 0.1 and max(drawn) - min(drawn) >= 0.4 and own + MARGIN < min(d)


def first_clue_settles(r: dict[str, Any]) -> bool:
    """Is the free clue clearly closer to the recorded type than to every other suspect?"""
    c = r["clues"][0]
    d = [abs(c["x"] - v) for v in c["s"]]
    own = d.pop(r["label"])
    return own + CLEAR < min(d)


def trim(r: dict[str, Any], keep: list[int]) -> dict[str, Any]:
    """The same round with only the suspects ``keep``."""
    return {
        "neuron_id": r["neuron_id"],
        "lineup": [r["lineup"][j] for j in keep],
        "label": keep.index(r["label"]),
        "clues": [{**c, "s": [c["s"][j] for j in keep]} for c in r["clues"]],
        "size": {**r["size"], "s": [r["size"]["s"][j] for j in keep]},
    }


def simple(r: dict[str, Any], pairs: set[str]) -> dict[str, Any] | None:
    """A round for newcomers: three suspects, all one-per-side pairs, one scale for every feather.

    The twin must be the closest by eye: far closer when the computer finds it, closer by a
    visible step when the computer picks another. No shape may look nearly empty.
    """
    a, best, clues = r["label"], r["computer"], r["clues"]
    drawn = [sum(c["s"][j] for c in clues) for j in range(len(r["lineup"]))]
    rest = [j for j in range(len(drawn)) if j not in {a, best} and r["lineup"][j] in pairs]
    keep = list(dict.fromkeys([a, best, *sorted(rest, key=lambda j: -drawn[j])]))[:3]
    if len(clues) < 8 or len(keep) < 3 or not {r["lineup"][j] for j in keep} <= pairs:
        return None
    longest = max(max(c["x"], *(c["s"][j] for j in keep)) for c in clues)
    own, *others = (sum(abs(c["x"] - c["s"][j]) for c in clues) / longest for j in keep)
    gap, ratio = (0.8, 1.8) if best == a else (0.12, 1.2)
    ok = (
        min(others) > own + gap
        and min(others) > own * ratio
        and max(c["x"] for c in clues) > longest / 2
        and min(drawn[j] for j in keep) > sum(c["x"] for c in clues) / 4
    )
    return {**trim(r, keep), "computer": keep.index(best)} if ok else None


BRAIN = {
    "central_brain_intrinsic",
    "optic_lobe_intrinsic",
    "visual_projection",
    "visual_centrifugal",
    "descending",
}
"""Classes of cells that sit in the brain, not the nerve cord."""


def pick_simple(
    builder: RoundBuilder, records: list[dict[str, Any]], pairs: set[str], skip: set[str], seed: int
) -> list[dict[str, Any]]:
    """Up to 9 computer hits and 6 misses for newcomers, all brain cells."""
    rng = np.random.default_rng(seed)
    meta = builder.m.matrix.meta
    brain = set(meta["neuron_id"][meta["super_class"].isin(sorted(BRAIN))].tolist())
    left = {True: 9, False: 6}
    out: list[dict[str, Any]] = []
    for row in records:
        label, best = str(row["cell_type"]), str(row["best_type"])
        hit = label == best
        if not left[hit] or label in skip or not {label, best} <= pairs:
            continue
        if row["neuron_id"] not in brain or (not hit and row["best_type_unblanked"] == label):
            continue
        r = builder.describe(row, rng)
        if CATCH_ALL.search(label + best) or not (e := simple(r, pairs)):
            continue
        out.append(e)
        left[hit] -= 1
    return out


def practice(r: dict[str, Any]) -> dict[str, Any] | None:
    """The same round with three suspects, if the match is plain to see; else None.

    The twin is almost identical, both others are far off, and neither of them looks empty.
    """
    drawn = [sum(c["s"][j] / max(c["x"], *c["s"]) for c in r["clues"]) for j in range(4)]
    wrong = sorted((j for j in range(4) if j != r["label"]), key=lambda j: drawn[j])
    keep = [j for j in range(4) if j != wrong[0]]
    r = trim(r, keep)
    d = fit(r)
    own = d.pop(r["label"])
    plain = len(r["clues"]) == 8 and own < 0.6 and min(d) > 4 and drawn[wrong[1]] > 1.5
    return r if plain else None


def pick_practice(
    builder: RoundBuilder, records: list[dict[str, Any]], pairs: set[str], seed: int
) -> dict[str, Any] | None:
    """The first computer hit that is plain to see and whose types are all one-per-side pairs,
    so that "twin" is literally true: one cell on the right, one on the left."""
    rng = np.random.default_rng(seed)
    for row in records:
        if row["best_type"] == row["cell_type"] and row["cell_type"] in pairs:
            r = builder.describe(row, rng)
            if len(r["lineup"]) == 4 and (p := practice(r)) and set(p["lineup"]) <= pairs:
                return p
    return None


def build_rounds(
    matcher: SideMatcher, matches: pd.DataFrame, n: int = 30, seed: int = 20261223
) -> dict[str, Any]:
    """Half computer hits, half misses; at most one neuron per type, in random order.

    Every round is ``fair``. In EASY of the hits the free clue alone is a clear giveaway.
    """
    side = {"left": "right", "right": "left"}[matcher.reference_side]
    t = testable(matches)
    t = cast("pd.DataFrame", t[t["side"] == side])
    hit = (t["best_type"] == t["cell_type"]).to_numpy(dtype=float)
    per_type = np.bincount(pd.factorize(t["cell_type"])[0], hit)
    per_type = per_type / np.bincount(pd.factorize(t["cell_type"])[0])
    rng = np.random.default_rng(seed)
    builder = RoundBuilder(matcher)
    one = t.sample(frac=1.0, random_state=seed).drop_duplicates(subset=["cell_type"])
    want = {"easy": min(EASY, n // 2), "miss": n // 2}
    want["hard"] = n - sum(want.values())
    got: dict[str, list[dict[str, Any]]] = {k: [] for k in want}
    records: list[dict[str, Any]] = one.to_dict("records")  # pyright: ignore[reportAssignmentType]
    n_side = pd.crosstab(matches["cell_type"], matches["side"])
    alone = [
        str(k) for k, row in zip(n_side.index, n_side.to_numpy(), strict=True) if (row == 1).all()
    ]
    pairs = set(alone)
    warm_up = pick_practice(builder, records, pairs, seed)
    used = warm_up["lineup"][warm_up["label"]] if warm_up else None
    for row in records:
        if all(len(got[k]) == want[k] for k in want):
            break
        label, best = str(row["cell_type"]), str(row["best_type"])
        if label == used or CATCH_ALL.search(label) or CATCH_ALL.search(best):
            continue
        # A miss must not be caused only by blanking the cell's own type as a partner.
        if label != best and row["best_type_unblanked"] == label:
            continue
        kinds = ("easy", "hard") if label == best else ("miss",)
        if all(len(got[k]) == want[k] for k in kinds):
            continue
        r = builder.describe(row, rng)
        if len(r["lineup"]) < 4 or len(r["clues"]) < 6:
            continue
        if not fair(r):
            continue
        kind = "miss" if label != best else "easy" if first_clue_settles(r) else "hard"
        if len(got[kind]) < want[kind]:
            got[kind].append({"kind": kind, "opener": good_opener(r), **r})
    rounds = [r for v in got.values() for r in v]
    skip = {str(used), *(r["lineup"][r["label"]] for r in rounds)}
    return {
        "dataset": "malecns@1.0",
        "seed": seed,
        "tested": len(t),
        "agree": int(np.count_nonzero(hit)),
        "agree_per_type": round(float(per_type.mean()), 4),
        "types": len(matcher.atlas.labels),
        "min_synapses": MIN_SYNAPSES,
        "counts": {k: len(v) for k, v in got.items()},
        "practice": warm_up,
        "simple": pick_simple(builder, records, pairs, skip, seed),
        "rounds": rounds,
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
