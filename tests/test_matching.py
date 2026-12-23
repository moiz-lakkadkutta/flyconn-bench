"""Left/right matching and game rounds on a small synthetic brain."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from flyconn.compare.scoring import score
from flyconn.graph.matrix import ConnectivityMatrix

from flyconn_bench.matching import SideMatcher
from flyconn_bench.rounds import (
    build_rounds,
    fair,
    first_clue_settles,
    fit,
    good_opener,
    practice,
    simple,
    write_game,
)
from flyconn_bench.rush import placed, wing_difference
from flyconn_bench.swaps import is_suspect, strength, swap_margin

N_TYPES = 30


@pytest.fixture(scope="module")
def matcher() -> SideMatcher:
    """30 types x 2 sides x 2 cells with type-specific, noisy wiring; T0 is mislabelled as T1."""
    rng = np.random.default_rng(3)
    types = np.repeat([f"T{i:02d}" for i in range(N_TYPES)], 4)
    side = np.tile(["left", "left", "right", "right"], N_TYPES)
    ids = np.arange(1, len(types) + 1)
    pref = rng.gamma(0.3, 1.0, (N_TYPES, N_TYPES)) * 40
    code = np.repeat(np.arange(N_TYPES), 4)
    w = rng.poisson(pref[np.ix_(code, code)] * rng.uniform(0.6, 1.4, (len(ids), len(ids))))
    np.fill_diagonal(w, 0)
    pre, post = np.nonzero(w >= 5)
    neurons = pd.DataFrame(
        {"neuron_id": ids, "cell_type": types, "side": side, "nt_pred": "acetylcholine"}
    )
    neurons["super_class"] = "central_brain_intrinsic"
    # Swap the names of two types on the right only: a labelling error to be found.
    right = neurons["side"] == "right"
    swap = {"T00": "T01", "T01": "T00"}
    neurons.loc[right, "cell_type"] = neurons.loc[right, "cell_type"].replace(swap)
    edges = pd.DataFrame({"pre": ids[pre], "post": ids[post], "weight": w[pre, post]})
    return SideMatcher.build(ConnectivityMatrix.from_frames(neurons, edges), "left")


def test_shortlist_gives_flyconns_answer(matcher: SideMatcher) -> None:
    for t, rows in matcher.queries.items():
        fast = matcher.match_type(t, shortlist=8)
        slow = score(matcher.atlas.masked((t,)), matcher.counts.rows(rows).profiles(mask=(t,)))
        assert fast["best_type"].tolist() == slow.top1.tolist()
        np.testing.assert_allclose(fast["best_similarity"], slow.s1)


def test_swapped_labels_are_found(matcher: SideMatcher) -> None:
    assert set(matcher.match_type("T00")["best_type"]) == {"T01"}
    assert set(matcher.match_type("T01")["best_type"]) == {"T00"}
    assert (matcher.match_type("T00")["label_rank"] > 1).all()
    assert (matcher.match_type("T05")["label_rank"] == 1).all()


def test_rounds_describe_the_data(matcher: SideMatcher, tmp_path: Path) -> None:
    matches = pd.concat([matcher.match_type(t) for t in matcher.queries], ignore_index=True)
    d = build_rounds(matcher, matches, n=10)
    assert d["rounds"]
    meta = matcher.matrix.meta.reset_index(drop=True)
    w = matcher.matrix
    for r in d["rounds"]:
        assert len(set(r["lineup"])) == 4
        row = int(w.index_of(np.array([r["neuron_id"]]))[0])
        assert meta["cell_type"][row] == r["lineup"][r["label"]]
        assert meta["side"][row] == "right"
        assert not {c["partner"] for c in r["clues"]} & set(r["lineup"])
        assert (r["kind"] in {"easy", "hard"}) == (r["label"] == r["computer"])
        assert fair(r)
        assert all(max(c["s"]) > 0 for c in r["clues"])
        for c in r["clues"]:  # recompute each mystery-cell share from the raw matrix
            weights = w.weights[row] if c["way"] == "out" else w.weights[:, row].T
            v = np.asarray(weights.toarray(), dtype=float).ravel()
            share = v[(meta["cell_type"] == c["partner"]).to_numpy()].sum() / v.sum()
            assert c["x"] == pytest.approx(share, abs=1e-4)
    assert d == build_rounds(matcher, matches, n=10)  # same seed, same game
    (tmp_path / "template.html").write_text("<script>const D=/*DATA*/;</script>")
    page = write_game(d, tmp_path).read_text()
    assert json.loads(page.removeprefix("<script>const D=").removesuffix(";</script>")) == d


def test_fit_fair_and_opener() -> None:
    r = {
        "label": 0,
        "lineup": ["a", "b", "c", "d"],
        "clues": [{"x": 0.5, "s": [0.4, 0.45, 0.0, 0.0]}, {"x": 0.3, "s": [0.3, 0.1, 0.3, 0.3]}],
    }
    assert fit(r) == pytest.approx([0.2, 0.1 + 2 / 3, 1.0, 1.0])
    assert fit(r, 1) == pytest.approx([0.2, 0.1, 1.0, 1.0])
    assert fair(r)
    assert not first_clue_settles(r)
    assert not good_opener(r)  # two of the shapes are empty
    r["clues"][0]["s"] = [0.5, 0.3, 0.2, 0.1]
    assert good_opener(r)
    r["clues"] = [{"x": 0.5, "s": [0.48, 0.5, 0.0, 0.0]}]
    assert not fair(r)


def test_practice_needs_a_plain_match() -> None:
    r = {
        "neuron_id": 7,
        "label": 1,
        "lineup": ["empty", "twin", "b", "c"],
        "clues": [{"x": 0.2, "s": [0.0, 0.2, 0.05, 0.08]}] * 8,
        "size": {"x": 100, "s": [1, 2, 3, 4]},
    }
    p = practice(r)
    assert p is not None
    assert p["lineup"] == ["twin", "b", "c"]
    assert p["label"] == 0
    assert p["size"]["s"] == [2, 3, 4]
    r["clues"] = [{"x": 0.2, "s": [0.0, 0.1, 0.05, 0.08]}] * 8
    assert practice(r) is None


def test_simple_rounds_are_clear_and_literal_pairs() -> None:
    r = {
        "neuron_id": 7,
        "label": 0,
        "computer": 0,
        "lineup": ["twin", "a", "b", "many"],
        "clues": [{"x": 0.2, "s": [0.19, 0.06, 0.08, 0.2]}] * 8,
        "size": {"x": 100, "s": [1, 2, 3, 4]},
    }
    pairs = {"twin", "a", "b"}
    e = simple(r, pairs)
    assert e is not None
    assert (e["lineup"], e["label"], e["computer"]) == (["twin", "b", "a"], 0, 0)
    assert simple(r, {"twin", "a"}) is None
    r["clues"] = [{"x": 0.2, "s": [0.1, 0.09, 0.08, 0.2]}] * 8
    assert simple(r, pairs) is None  # too close to call by eye


def test_swap_margin_finds_exchanged_names() -> None:
    rng = np.random.default_rng(1)
    a, b = rng.random(50), rng.random(50)
    near = [a, a + 0.05 * rng.random(50), b, b + 0.05 * rng.random(50)]
    assert swap_margin(*near) < 0
    assert swap_margin(near[0], near[3], near[2], near[1]) == pytest.approx(-swap_margin(*near))


def test_suspects_need_both_directions() -> None:
    r = {"margin": 0.1, "margin_outputs": 0.1, "margin_inputs": 0.02, "support": 1.0}
    assert is_suspect(r)
    assert not is_suspect({**r, "margin_inputs": -0.01})
    assert not is_suspect({**r, "support": 0.9})


def test_strength_needs_a_gain_in_one_direction() -> None:
    r = {
        "check2_outputs_as_published": 0.62,
        "check2_outputs_swapped": 0.63,
        "check2_inputs_as_published": 0.82,
        "check2_inputs_swapped": 0.83,
    }
    assert strength(r) == "close call"
    assert strength({**r, "check2_outputs_swapped": 0.70}) == "clearer"


def test_wing_difference_is_a_share() -> None:
    a, b = [1.0] * 8, [0.0] * 8
    assert wing_difference(a, a) == 0
    assert wing_difference(a, b) == pytest.approx(wing_difference(b, a))
    assert 0.8 < wing_difference(a, b) < 1


def test_feather_places_ignore_which_way_round() -> None:
    rng = np.random.default_rng(3)
    f = {k: rng.random(8).tolist() for k in ("xl", "xr", "yl", "yr")}
    swapped = {**f, "xr": f["yr"], "yr": f["xr"]}
    a, b = placed(f), placed(swapped)
    assert a["xl"] == b["xl"] and a["xr"] == b["yr"]
    assert sorted(a["xl"]) == sorted(f["xl"])
