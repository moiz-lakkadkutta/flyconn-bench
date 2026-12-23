"""Find pairs of cell types whose left/right names look swapped (docs/name-that-neuron-next.md).

For types with one cell per side, take each type X and its closest other type Y. If the names are
right, X-right resembles X-left. If they were swapped on one side, X-right resembles Y-left and
Y-right resembles X-left. Wiring only: a flag is a question for a person, not a correction.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any, cast

import duckdb
import numpy as np
import pandas as pd

from flyconn_bench.matching import SideMatcher
from flyconn_bench.rounds import CATCH_ALL, testable

MIN_MARGIN = 0.05
MIN_SUPPORT = 0.99
N_FEATHERS = 8
BOOTSTRAPS = 1000
CLEAR_GAIN = 0.03


def cosine(a: np.ndarray, b: np.ndarray) -> float:
    return float(a @ b / np.sqrt((a @ a) * (b @ b) + 1e-12))


def swap_margin(xl: np.ndarray, xr: np.ndarray, yl: np.ndarray, yr: np.ndarray) -> float:
    """Similarity with the names swapped minus similarity as published; above 0 favours a swap."""
    return cosine(xr, yl) + cosine(yr, xl) - cosine(xr, xl) - cosine(yr, yl)


class SwapFinder:
    def __init__(self, matcher: SideMatcher, matches: pd.DataFrame) -> None:
        self.m = matcher
        self.vocab = [str(v) for v in matcher.atlas.vocab.tolist()]
        self.width = len(self.vocab)
        self.column = {v: i for i, v in enumerate(self.vocab)}
        self.unnamed = np.array([bool(CATCH_ALL.search(v)) for v in self.vocab] * 2)
        n = pd.crosstab(matches["cell_type"], matches["side"])
        alone = {
            str(k)
            for k, v in zip(n.index, n.to_numpy(), strict=True)
            if v.shape == (2,) and (v == 1).all()
        }
        t = testable(matches)
        t = cast("pd.DataFrame", t[t["cell_type"].isin(sorted(alone))])
        self.rows: dict[tuple[str, str], dict[str, Any]] = {
            (str(r["cell_type"]), str(r["side"])): r for r in t.to_dict("records")
        }
        self.types = sorted(
            k
            for k, s in self.rows
            if s == "right" and (k, "left") in self.rows and not CATCH_ALL.search(k)
        )

    @lru_cache(maxsize=4)  # noqa: B019 - one finder per run
    def profiles(self, x: str, y: str) -> list[np.ndarray]:
        """Shares of outputs then inputs per partner type, for x-left, x-right, y-left, y-right."""
        keys = [(x, "left"), (x, "right"), (y, "left"), (y, "right")]
        p = self.m.counts.rows(np.array([self.rows[k]["row"] for k in keys])).profiles()
        d = np.asarray(p.todense(), dtype=float)
        for name in (x, y):  # the names in question must not be evidence for themselves
            if name in self.column:
                d[:, [self.column[name], self.column[name] + self.width]] = 0.0
        return list(d)

    def neighbours(self) -> list[tuple[str, str]]:
        """Each type with its most similar other one-per-side type."""
        known = set(self.types)
        pairs: set[tuple[str, str]] = set()
        for x in self.types:
            for y in self.rows[(x, "right")]["candidates"]:
                if y != x and y in known:
                    pairs.add((min(x, y), max(x, y)))
                    break
        return sorted(pairs)

    def judge(self, x: str, y: str, seed: int = 0) -> dict[str, Any]:
        """All evidence for one pair; the bootstrap resamples partner types."""
        p = self.profiles(x, y)
        margin = swap_margin(p[0], p[1], p[2], p[3])
        r: dict[str, Any] = {"x": x, "y": y, "margin": margin, "support": float("nan")}
        r["margin_outputs"] = swap_margin(*(v[: self.width] for v in p))
        r["margin_inputs"] = swap_margin(*(v[self.width :] for v in p))
        r["as_published"] = (cosine(p[1], p[0]) + cosine(p[3], p[2])) / 2
        r["swapped"] = r["as_published"] + margin / 2
        if margin > 0:
            used = np.flatnonzero(np.sum(p, axis=0))
            rng = np.random.default_rng(seed)
            draws = (rng.choice(used, len(used)) for _ in range(BOOTSTRAPS))
            r["support"] = float(np.mean([swap_margin(*(v[i] for v in p)) > 0 for i in draws]))
        for k, (name, side) in {
            "x_left": (x, "left"),
            "x_right": (x, "right"),
            "y_left": (y, "left"),
            "y_right": (y, "right"),
        }.items():
            r[k] = int(self.rows[(name, side)]["neuron_id"])
        return r

    @lru_cache(maxsize=4)  # noqa: B019 - one finder per run
    def _orders(self, x: str, y: str) -> tuple[list[int], list[int]]:
        """Partner columns by how much they separate the pair, and by total size."""
        p = self.profiles(x, y)
        gap = np.abs(p[0] - p[2]) + np.abs(p[1] - p[3]) + np.abs(p[0] - p[3]) + np.abs(p[1] - p[2])
        size = np.sum(p, axis=0)
        gap[self.unnamed] = size[self.unnamed] = 0.0
        orders = [np.argsort(-v, kind="stable") for v in (gap, size)]
        return orders[0].tolist()[: 2 * N_FEATHERS], orders[1].tolist()[: 2 * N_FEATHERS]

    def feathers(self, x: str, y: str, telling: int = N_FEATHERS) -> dict[str, Any]:
        """The partners on which x and y differ most, counting both sides equally, so the choice
        does not depend on which way round the names are. With ``telling`` below eight, the rest
        are the largest remaining partners, which look-alikes tend to share."""
        p = self.profiles(x, y)
        by_gap, by_size = self._orders(x, y)
        first = by_gap[:telling]
        rest = [i for i in by_size if i not in first][: N_FEATHERS - telling]
        top = sorted(int(i) for i in [*first, *rest])
        big = np.maximum(np.max([v[top] for v in p], axis=0), 1e-12)
        d = [np.round(v[top] / big, 3).tolist() for v in p]
        names = [("to " if i < self.width else "from ") + self.vocab[i % self.width] for i in top]
        return {"x": x, "y": y, "partners": names, "xl": d[0], "xr": d[1], "yl": d[2], "yr": d[3]}


def lopsided(left: list[float], right: list[float]) -> float:
    """Mean difference in feather length between two halves, 0 to 1."""
    return float(np.mean(np.abs(np.array(left) - np.array(right))))


def is_suspect(r: dict[str, Any]) -> bool:
    """Swapped fits better overall, in outputs and inputs separately, and in 99% of resamples."""
    return (
        r["margin"] > MIN_MARGIN
        and min(r["margin_outputs"], r["margin_inputs"]) > 0
        and r["support"] >= MIN_SUPPORT
    )


def second_check(edges: Path, neurons: Path, pair: dict[str, Any]) -> dict[str, float]:
    """The pair judged another way: every connection (no 5-synapse floor), square-root counts,
    partners split into same and opposite side, names in question not hidden.

    Returns the mean cosine as published and swapped, for outputs and inputs.
    """
    keys = ("x_left", "x_right", "y_left", "y_right")
    ids = [int(pair[k]) for k in keys]
    r: dict[str, float] = {}
    with duckdb.connect() as con:
        for way, own, other in (("outputs", "pre", "post"), ("inputs", "post", "pre")):
            rows = con.execute(
                f"""select e.{own} as cell, n.cell_type,
                       case when n.side = m.side then 'same'
                            when n.side in ('left', 'right') then 'opposite'
                            else 'middle' end as rel,
                       sqrt(sum(e.weight)) as v
                    from read_parquet(?) e
                    join read_parquet(?) n on n.neuron_id = e.{other}
                    join read_parquet(?) m on m.neuron_id = e.{own}
                    where e.{own} in ({",".join(map(str, ids))}) and n.cell_type is not null
                    group by 1, 2, 3""",
                [str(edges), str(neurons), str(neurons)],
            ).df()
            wide = rows.pivot_table(index="cell", columns=["cell_type", "rel"], values="v")
            xl, xr, yl, yr = wide.reindex(ids).fillna(0.0).to_numpy(dtype=float)
            r[f"check2_{way}_as_published"] = (cosine(xl, xr) + cosine(yl, yr)) / 2
            r[f"check2_{way}_swapped"] = (cosine(xl, yr) + cosine(yl, xr)) / 2
    return r


def strength(r: dict[str, Any]) -> str:
    """ "clearer" if the second check gains at least CLEAR_GAIN in outputs or inputs."""
    gains = [
        r[f"check2_{w}_swapped"] - r[f"check2_{w}_as_published"] for w in ("outputs", "inputs")
    ]
    return "clearer" if max(gains) >= CLEAR_GAIN else "close call"


def build_next(
    finder: SwapFinder, edges: Path, neurons: Path, seed: int = 20261223
) -> tuple[dict[str, Any], pd.DataFrame]:
    """Data for next.html, and the table of every suspected swap.

    ``clean``: names clearly right and halves alike; the page mixes these up itself for practice.
    ``odd``: names right although the halves look unlike, so a player can be wrong.
    ``suspects``: flagged by ``is_suspect``, "clearer" in the second check, and visible, so
    swapping makes both shapes more even.
    """
    rng = np.random.default_rng(seed)
    judged = [finder.judge(x, y) for x, y in finder.neighbours()]
    clean, odd, suspects = [], [], []
    for i in rng.permutation(len(judged)).tolist():
        r = judged[i]
        f = finder.feathers(r["x"], r["y"])
        now = [lopsided(f["xl"], f["xr"]), lopsided(f["yl"], f["yr"])]
        then = [lopsided(f["xl"], f["yr"]), lopsided(f["yl"], f["xr"])]
        if is_suspect(r):
            r.update(second_check(edges, neurons, r))
            r["strength"] = strength(r)
            r["visible"] = float(np.mean(now) - np.mean(then)) > MIN_MARGIN
            if r["visible"] and r["strength"] == "clearer":
                ids = {k: r[k] for k in ("x_left", "x_right", "y_left", "y_right")}
                fits = {k: round(r[k], 3) for k in ("as_published", "swapped")}
                suspects.append({**f, **ids, **fits})
        elif len(clean) < 40 and r["margin"] < -0.8 and max(now) < 0.13 and min(then) > 0.55:
            clean.append(f)
        elif len(odd) < 6 and r["margin"] < -0.1 and min(now) > 0.2 and np.mean(now) < 0.45:
            if np.mean(then) > np.mean(now) + 0.12:
                ids = {k: r[k] for k in ("x_left", "x_right", "y_left", "y_right")}
                fits = {k: round(r[k], 3) for k in ("as_published", "swapped")}
                odd.append({**f, **ids, **fits})
    margins = np.array([r["margin"] for r in judged])
    table = pd.DataFrame([r for r in judged if is_suspect(r)]).sort_values(
        "margin", ascending=False
    )
    data = {
        "dataset": "malecns@1.0",
        "pairs": len(judged),
        "flagged": len(table),
        "close": table["strength"].tolist().count("close call"),
        "detectable": round(float(np.mean(margins < -MIN_MARGIN)), 3),
        "clean": clean,
        "odd": odd,
        "suspects": suspects,
    }
    return data, table.round(4)


def write_next(data: dict[str, Any], table: pd.DataFrame, folder: Path) -> Path:
    """Write next.html from template-next.html, and the suspects as CSV."""
    (folder / "data").mkdir(exist_ok=True)
    # Verdicts from a separate look at the cells' skeletons, entered by hand; not recomputed here.
    shapes = folder / "data" / "swap-shapes.csv"
    if shapes.exists():
        table = table.merge(pd.read_csv(shapes), on=["x", "y"], how="left")
        table["shape"] = table["shape"].fillna("not checked")
    table.to_csv(folder / "data" / "suspected-swaps.csv", index=False)
    page = (folder / "template-next.html").read_text()
    fonts = folder / "fonts.css"
    page = page.replace("/*FONTS*/", fonts.read_text() if fonts.exists() else "")
    out = folder / "next.html"
    out.write_text(page.replace("/*DATA*/", json.dumps(data, separators=(",", ":"))))
    return out
