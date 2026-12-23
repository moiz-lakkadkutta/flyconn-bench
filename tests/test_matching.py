"""Left/right matching and the game's data, on a small synthetic brain."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from flyconn.compare.scoring import score
from flyconn.graph.matrix import ConnectivityMatrix

from flyconn_bench.matching import SideMatcher
from flyconn_bench.rush import placed, wing_difference, write_rush
from flyconn_bench.swaps import is_suspect, strength, swap_margin, write_swaps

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


def test_game_page_holds_the_data(tmp_path: Path) -> None:
    d = {"pairs": [["A", "B", "00"]], "gold": []}
    (tmp_path / "template.html").write_text("<script>const D=/*DATA*/;</script>")
    page = write_rush(d, tmp_path)
    assert page.name == "index.html"
    text = page.read_text().removeprefix("<script>const D=").removesuffix(";</script>")
    assert json.loads(text) == d


def test_swap_table_keeps_shape_verdicts(tmp_path: Path) -> None:
    (tmp_path / "swap-shapes.csv").write_text("x,y,shape,shape_note\nA,B,cannot tell,\n")
    table = pd.DataFrame({"x": ["A", "C"], "y": ["B", "D"], "margin": [0.2, 0.1]})
    out = pd.read_csv(write_swaps(table, tmp_path))
    assert out["shape"].tolist() == ["cannot tell", "not checked"]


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
