# Name That Neuron: what next?

> Removed on 2026-12-23: the "Mixed-up twins" page (`next.html`). The game is now Catch the fakes ([design](name-that-neuron-rush.md)). Kept as a record; the list of suspected swaps below is for MaleCNS v1.0.

> **Checked against MaleCNS v1.0.1 on 2026-12-29: no swap confirmed.** None of the seven pairs had its names exchanged
> in the newer release, and neither did any of the 3,621 other pairs. That gives the suspicions no support, but does not
> prove the published names right. SMP555 and SMP556 are no longer two types: v1.0.1 calls all four cells SMP555, so
> that pair is closed. The v1.0.1 file was made before this list was public, so its authors were not reacting to it.

2026-12-23. The owner played it and said it was boring, and asked for "more usefull or fun or both".

## Why it is boring

1. **One action, always.** Every round is "compare shapes, pick one". Rules were added; the action never changed.
2. **The player redoes solved work.** The computer matches 96.4% of cells. A right answer is worth nothing to anyone.
3. **Nothing is at stake and nothing is discovered.** The answer was known before the player arrived.

## Three directions

| | 1. Mixed-up twins (built) | 2. The accused | 3. Cases computers disagree on |
|---|---|---|---|
| Core action | **Scan and repair.** Find the two lopsided pairs, flip them, decide which way fits | **Rule out.** Choose which evidence to open; each piece clears suspects; accuse one | Same as now: pick the best match |
| After round 5 | Practice ends and nobody planted the mistakes: they are in a published map. Odd-but-right pairs can fool you | The order you open evidence is a strategy, and it differs per case | Little. The same action on harder cells |
| Who gets something | A modeller or fly lab about to use, say, SMP555 or MBON34 by name: a short list of names to check first, with cell numbers and evidence | Nobody yet. It would rest on a course teacher assigning it, and we have no evidence of one | A map curator: a ranked list of doubtful labels |
| Data | **Yes.** See below | **Partly.** Inputs, outputs, size, transmitter and lineage exist, but close look-alikes usually share transmitter and lineage, so those clues rarely clear anyone. No shapes or positions here | **Partly.** 3,993 well-wired cells fit another type better, but we have one method, not several that disagree |
| Verdict | **Fun and useful** | **Fun only** | **Useful only.** The list does not need a game |

## What the data says about direction 1

Take two look-alike types X and Y with one cell per side. If their names were exchanged on one side,
X-right looks like Y-left and Y-right looks like X-left. `flyconn-bench swaps` checks this for 3,628 pairs.
A pair is flagged only if swapped fits better overall (by more than 0.05), in outputs and inputs separately,
and in 99% of resamples of the partner types. **Seven are flagged**, in
[`suspected-swaps.csv`](../games/name-that-neuron/data/suspected-swaps.csv): CB1287/MBON34, GNG450/GNG451,
SMP555/SMP556, SMP002/SMP004, SMP236/SMP242, SMP538/SMP599, SMP579/SMP583. In 98% of the pairs an
exchange would be big enough to pass the first of these tests.

**Second check, done another way** (first run by the hub session with separate code, now part of the command): all
connections, square-root counts, partners split by same or opposite side. Mean similarity as published to swapped:

| Pair | Outputs | Inputs | Strength |
|---|---|---|---|
| CB1287/MBON34 | 0.630 to 0.725 | 0.729 to 0.738 | clearer |
| GNG450/GNG451 | 0.769 to 0.803 | 0.811 to 0.850 | clearer |
| SMP555/SMP556 | 0.793 to 0.844 | 0.784 to 0.841 | clearer |
| SMP002/SMP004 | 0.863 to 0.880 | 0.773 to 0.840 | clearer |
| SMP236/SMP242 | 0.624 to 0.630 | 0.816 to 0.826 | close call |
| SMP538/SMP599 | 0.748 to 0.762 | 0.794 to 0.809 | close call |
| SMP579/SMP583 | 0.755 to 0.801 | 0.787 to 0.809 | clearer |

All seven lean the same way, but two only barely. "Clearer" means a gain of at least 0.03 in outputs or inputs, a line
drawn after seeing these numbers. Both checks use the same wiring, so they are not independent evidence.

**The two types may not be distinct.** For six of the seven pairs (all but CB1287/MBON34), the map's own column of
matches to the female fly map gives both types the same label. So that match does not separate them, and the
difference between the two types may itself be uncertain. Then "swapped" would be the wrong question.

**Shape check** (done by another session, 2026-12-23, scored blind against 149 control pairs; I read the note and did not
rerun it). Comparing the cells' skeletons, shape leans to a swap in three pairs, all "moderate": SMP002/SMP004,
SMP555/SMP556 and SMP538/SMP599. The last is fragile: it rests on a few branches, and it is a close call in wiring. The
other four are "cannot tell", including CB1287/MBON34, which has the largest wiring signal. No pair is backed as published.
The verdicts are in the `shape` column. They are not proof: the same rule called a swap in 2 of 49 hard controls assumed
to be named correctly, shape and wiring are linked (cells that branch in the same place meet the same partners), and
"cannot tell" does not clear a pair. Best one to show an expert first: SMP002/SMP004 (SMP555/SMP556 was merged in v1.0.1).

**What it cannot say.** The seven were found by wiring only. Neither check can tell which side is wrong, or rule
out that the two sides of this fly truly differ. The names may rest on something wiring does not show.
v1.0 is the newest version on the project site today; whether the authors already know is unchecked.

**Useful to whom, honestly.** The person: someone who selects these cells by name and side for a simulation
or an experiment. The moment: before they run it. They leave with the cell numbers to look up. They come
back when a new map version, or another map, is released, by running one command. **The computer found the
list; the player did not.** A player adds a second look, on eight partners instead of all. One player's call is
not evidence. Many blind calls might be, but collecting them is not built and would need consent.

**Limit.** The two close calls are left out of the game and one more pair is not visible by eye. That leaves four
pairs: two games of two. After that only practice is new.

## Assumptions without evidence

- That anyone uses these 14 types soon, or would check a list like this. No researcher was asked.
- That map curators want such reports, and in this form.
- That finding a possible mistake feels better than winning points. No real person has played it.

## The prototype

`games/name-that-neuron/next.html`: three practice trays that we mixed up, then five real cases (two flagged,
three odd but best as published), then a case file to save. No true answer is known for a real case, so the game only
says whether you and the check agree. The current game is untouched.

**Played by its author (an AI, from screenshots).** At 390x844 and 1280x800 I judged 12 real cases before seeing any
answer: 9 agreed with the full check. A script had already picked out the two odd pairs, two flagged cases came up
twice, two weak pairs were still in, and this was before pairs could be flipped back and forth. So it shows the decision is neither obvious nor
random, not that people can do it. The two-minute length is an estimate.

**Would I play a second time? Once, yes; a third time, no.** Finding the odd pairs is easy. Deciding whether to keep
the swap is the good part, and "nobody planted this one" gives it weight. But the second game uses up the real cases.

**If it goes on:** an expert should look at SMP002/SMP004 (SMP555/SMP556 was merged in v1.0.1). Whether to report them to the map's
authors is the owner's decision. That is worth more than more levels.
