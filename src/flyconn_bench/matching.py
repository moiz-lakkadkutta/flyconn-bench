"""Match every neuron on one side of a brain to the cell types of the other side.

This is flyconn's partner-profile classifier (flyconn ADR-0010) used inside one dataset:
the reference is one side, the queries are the other side, and partners carry the dataset's
own type names. The query's own type is blanked as a partner name, as in flyconn's
benchmark. flyconn rebuilds the whole atlas for each blanked name; here only a shortlist of
the best candidates is rebuilt, which gives the same answer much faster
(``tests/test_matching.py`` compares the two).
"""

from __future__ import annotations

import os
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from functools import cached_property
from multiprocessing import get_context
from typing import Any

import numpy as np
import pandas as pd
import scipy.sparse as sp
from flyconn.compare.atlas import Atlas, atlas_from_matrix
from flyconn.compare.profiles import PartnerCounts, l2_rows, partner_counts
from flyconn.data.store import Store
from flyconn.graph.matrix import ConnectivityMatrix

MIN_WEIGHT = 5
SHORTLIST = 40
OTHER = {"left": "right", "right": "left"}


def _dense(x: Any) -> np.ndarray:
    return np.asarray(x.toarray(), dtype=float)


@dataclass
class SideMatcher:
    """Reference types from ``reference_side``; queries from the opposite side."""

    matrix: ConnectivityMatrix
    reference_side: str
    atlas: Atlas
    counts: PartnerCounts

    @classmethod
    def build(cls, m: ConnectivityMatrix, reference_side: str) -> SideMatcher:
        meta = m.meta
        typed = meta["cell_type"].notna() & (meta["cell_type"] != "")
        ref = typed & (meta["side"] == reference_side)
        frame = pd.DataFrame(
            {"t": meta["cell_type"][ref].astype(str), "i": np.asarray(m.neuron_ids)[ref.to_numpy()]}
        )
        groups = {str(k): v.tolist() for k, v in frame.groupby("t")["i"]}
        atlas = atlas_from_matrix(
            m, reference=f"{reference_side} side", groups=groups, vocabulary="cell_type"
        )
        names = [v if isinstance(v, str) else None for v in meta["cell_type"].tolist()]
        return cls(m, reference_side, atlas, partner_counts(m, names, vocab=atlas.vocab.tolist()))

    @cached_property
    def queries(self) -> dict[str, np.ndarray]:
        """Query-side neuron rows of each type that also exists on the reference side."""
        meta = self.matrix.meta
        known = set(self.atlas.labels.tolist())
        rows = np.flatnonzero((meta["side"] == OTHER[self.reference_side]).to_numpy())
        types = pd.Series(meta["cell_type"].astype(object).to_numpy()[rows])
        return {
            str(k): rows[np.asarray(v)]
            for k, v in types.groupby(types).indices.items()
            if k in known
        }

    @cached_property
    def _centroids_t(self) -> sp.csr_matrix:
        return sp.csr_matrix(self.atlas.centroids.T)

    @cached_property
    def _members(self) -> list[np.ndarray]:
        order = np.argsort(self.atlas.member_codes, kind="stable")
        return np.split(order, np.cumsum(self.atlas.n_members)[:-1])

    def _exact(self, q: sp.csr_matrix, codes: np.ndarray, mask: tuple[str, ...]) -> np.ndarray:
        """Cosine of query rows to the centroids of ``codes`` rebuilt without ``mask``."""
        parts = [self._members[c] for c in codes.tolist()]
        rows = np.concatenate(parts)
        prof = self.atlas.member_counts.rows(rows).profiles(mask=mask)
        group = np.repeat(np.arange(len(parts)), [len(p) for p in parts])
        agg = sp.csr_matrix(
            (np.ones(len(rows)), (group, np.arange(len(rows)))), shape=(len(parts), len(rows))
        )
        return _dense(q @ l2_rows(sp.csr_matrix(agg @ prof)).T)

    def match_type(self, cell_type: str, shortlist: int = SHORTLIST) -> pd.DataFrame:
        """Rank reference types for every query-side neuron labelled ``cell_type``."""
        rows = self.queries[cell_type]
        mask = (cell_type,)
        sub = self.counts.rows(rows)
        q = l2_rows(sub.profiles(mask=mask))
        labels = self.atlas.labels
        own = int(np.searchsorted(labels.astype(str), cell_type))
        rough = _dense(q @ self._centroids_t)
        k = min(shortlist, len(labels))
        codes = np.unique(np.append(np.argpartition(-rough, k - 1, axis=1)[:, :k].ravel(), own))
        s = self._exact(q, codes, mask)
        order = np.argsort(-s, axis=1, kind="stable")
        plain = _dense(l2_rows(sub.profiles()) @ self._centroids_t).argmax(axis=1)
        own_col = int(np.flatnonzero(codes == own)[0])
        n = len(rows)
        at = np.arange(n)
        return pd.DataFrame(
            {
                "neuron_id": np.asarray(self.matrix.neuron_ids)[rows],
                "row": rows,
                "cell_type": cell_type,
                "side": OTHER[self.reference_side],
                "best_type": labels[codes[order[:, 0]]],
                "best_similarity": s[at, order[:, 0]],
                "label_similarity": s[:, own_col],
                "label_rank": (s > s[:, [own_col]]).sum(axis=1) + 1,
                "best_type_unblanked": labels[plain],
                "candidates": [labels[codes[o[:6]]].tolist() for o in order],
                "synapses": np.asarray(sub.out.sum(axis=1) + sub.inn.sum(axis=1)).ravel(),
                "has_partners": np.asarray(q.getnnz(axis=1)) > 0,
            }
        )


_worker: dict[str, SideMatcher] = {}


def load_matrix(ref: str) -> ConnectivityMatrix:
    return ConnectivityMatrix.from_store(Store.open(ref), min_weight=MIN_WEIGHT)


def _init(ref: str) -> None:
    m = load_matrix(ref)
    for side in OTHER:
        _worker[side] = SideMatcher.build(m, side)


def _run(job: tuple[str, list[str]]) -> pd.DataFrame:
    side, types = job
    return pd.concat([_worker[side].match_type(t) for t in types], ignore_index=True)


def match_all(ref: str, workers: int = 6) -> pd.DataFrame:
    """Match both sides of ``ref`` against each other, one row per typed neuron."""
    m = load_matrix(ref)
    meta = m.meta
    sets = {
        s: set(meta["cell_type"][(meta["side"] == s) & meta["cell_type"].notna()].astype(str))
        for s in OTHER
    }
    shared = sorted((sets["left"] & sets["right"]) - {""})
    jobs = [(side, shared[i :: workers * 4]) for side in OTHER for i in range(workers * 4)]
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    ctx = get_context("spawn")
    with ProcessPoolExecutor(workers, mp_context=ctx, initializer=_init, initargs=(ref,)) as pool:
        frames: list[Any] = list(pool.map(_run, jobs))
    out = pd.concat(frames, ignore_index=True)
    return out.sort_values(["cell_type", "side", "neuron_id"], ignore_index=True)
