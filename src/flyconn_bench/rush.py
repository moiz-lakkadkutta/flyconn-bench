"""Data for Catch the fakes: butterflies whose two wings are a left and a right cell.

A real butterfly has the two cells of one type; a fake has cells of two look-alike types.
``wing_difference`` is the difficulty number: fold one wing onto the other, blur slightly, and
take the area that does not overlap as a share of all they cover (0 same, 1 nothing shared).
The page draws the wings from the same outline.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np

from flyconn_bench.swaps import SwapFinder, is_suspect, lopsided, second_check, strength

# Blind looks at 24 butterflies set these. With the plain area difference, 4 were called wrong even
# at 0.55: many small notches add up on paper but not at a glance. Hence the blur.
REAL_MAX = 0.09
FAKE_MIN = 0.44
BLUR = 12  # samples of 2 degrees to each side
N_ODD = 8
TELLING = (8, 5, 4, 3, 2, 1, 0)
BINS = (0.44, 0.48, 0.52, 0.56, 0.61, 0.67, 0.75, 1.01)
BASE = 0.26
FAN = [16 + j * 148 / 7 for j in range(8)]
DEGREES = [2.0, *FAN[:4], 90.0, *FAN[4:], 178.0]
# Longest partners go to the outer wing, by the mean of all four cells, so the order cannot
# depend on which way round the names are.
PLACES = [2, 1, 5, 6, 3, 0, 4, 7]
DIGITS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz-_"
HALVES = ("xl", "xr", "yl", "yr")
IDS = ("x_left", "x_right", "y_left", "y_right")


def _blend() -> np.ndarray:
    """Weights turning the ten knots into a radius every 2 degrees, eased between knots."""
    at, d = np.arange(2.0, 178.1, 2.0), np.array(DEGREES)
    i = np.clip(np.searchsorted(d, at, side="right") - 1, 0, len(d) - 2)
    u = (1 - np.cos(np.pi * (at - d[i]) / (d[i + 1] - d[i]))) / 2
    w = np.zeros((len(at), len(d)))
    w[np.arange(len(at)), i] = 1 - u
    w[np.arange(len(at)), i + 1] += u
    return w


BLEND = _blend()


def outline(half: list[float]) -> np.ndarray:
    """Wing radius from head to tail."""
    r = [BASE + (1 - BASE) * v for v in half]
    return BLEND @ np.array([0.14, *r[:4], 0.55 * min(r[3], r[4]), *r[4:], 0.14])


def glance(half: list[float]) -> np.ndarray:
    """Squared radius averaged over about 50 degrees: the wing as seen at a glance."""
    area = outline(half) ** 2
    box = np.ones(2 * BLUR + 1)
    return np.convolve(area, box, "same") / np.convolve(np.ones(len(area)), box, "same")


def wing_difference(left: list[float], right: list[float]) -> float:
    a, b = glance(left), glance(right)
    return float(np.abs(a - b).sum() / np.maximum(a, b).sum())


def placed(f: dict[str, Any]) -> dict[str, list[float]]:
    """The four halves with partners moved to their place on the wing."""
    order = np.argsort(-np.mean([f[k] for k in HALVES], axis=0), kind="stable")
    out: dict[str, list[float]] = {}
    for k in HALVES:
        wing = [0.0] * 8
        for rank, i in enumerate(order.tolist()):
            wing[PLACES[rank]] = f[k][i]
        out[k] = wing
    return out


def pack(h: dict[str, list[float]]) -> str:
    return "".join(DIGITS[round(v * 63)] for k in HALVES for v in h[k])


def build_rush(
    finder: SwapFinder, edges: Path, neurons: Path, seed: int = 20261223
) -> dict[str, Any]:
    """``pairs``: names well supported, real wings alike, fakes visibly different.
    ``gold``: clear suspects and odd-but-fitting pairs, mixed, with nothing telling them apart."""
    judged = [finder.judge(x, y) for x, y in finder.neighbours()]
    pairs, odd, suspects = [], [], []
    filled = [0] * (len(BINS) - 1)

    def rarity(option: tuple[int, str]) -> int:
        return filled[option[0]]

    for i in np.random.default_rng(seed).permutation(len(judged)).tolist():
        r = judged[i]
        f = finder.feathers(r["x"], r["y"])
        h = placed(f)
        gold = [r["x"], r["y"], pack(h), *(r[k] for k in IDS)]
        now = [lopsided(f["xl"], f["xr"]), lopsided(f["yl"], f["yr"])]
        then = [lopsided(f["xl"], f["yr"]), lopsided(f["yl"], f["xr"])]
        if is_suspect(r):
            clear = strength(second_check(edges, neurons, r)) == "clearer"
            if clear and np.mean(now) > np.mean(then) + 0.05:
                suspects.append(gold)
            continue
        if r["margin"] >= -0.1:
            continue
        # The same pair can be drawn from more or less telling partners; keep the drawing whose
        # difficulty is rarest so far, so that runs can climb from obvious to subtle.
        options: list[tuple[int, str]] = []
        for telling in TELLING:
            g = placed(finder.feathers(r["x"], r["y"], telling))
            # The page uses only the matching butterflies within REAL_MAX; one is enough here.
            if min(wing_difference(g["xl"], g["xr"]), wing_difference(g["yl"], g["yr"])) > REAL_MAX:
                continue
            least = min(wing_difference(g["xl"], g["yr"]), wing_difference(g["yl"], g["xr"]))
            if least >= FAKE_MIN:
                options.append((int(np.searchsorted(BINS, least, side="right")) - 1, pack(g)))
        if options:
            level, drawn = min(options, key=rarity)
            filled[level] += 1
            pairs.append([r["x"], r["y"], drawn])
        elif len(odd) < N_ODD and min(now) > 0.2 and np.mean(now) < 0.45:
            if np.mean(then) > np.mean(now) + 0.12:
                odd.append(gold)
    return {
        "dataset": "malecns@1.0",
        "checked": len(judged),
        "suspects": len(suspects),
        "real_max": REAL_MAX,
        "fake_min": FAKE_MIN,
        "pairs": pairs,
        "gold": sorted(suspects + odd),
    }


def write_rush(data: dict[str, Any], folder: Path) -> Path:
    page = (folder / "template.html").read_text()
    out = folder / "index.html"
    out.write_text(page.replace("/*DATA*/", json.dumps(data, separators=(",", ":"))))
    return out
