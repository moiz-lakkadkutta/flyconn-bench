# Playtest: sceptical connectomics researcher (2026-12-23)

**Paused at the owner's request; see "Not yet checked".** Simulated persona (AI), headless browser, 1280x800,
build `ee596f3`. Round 1 was played by clicking; the rest of game 1 and seven more games were scripted in the page
(all 30 cells seen). Shares, sizes, computer picks and ranks were recomputed from the MaleCNS v1.0 store with
separate code (the store itself was taken as given).

"Mismatch" = sum over the feathers of the length difference, each feather scaled to the biggest of the five.

## Wrong numbers or statements
1. **"All but 3 need more than the free feather" is false as a player reads it.** In 5 of those 12 (AVLP462,
   IN21A038, Mi4, L2, mAL_m11) the twin is already the closest on the free feather. Picking it scores 100 and the
   page says "You needed only the free feather." mAL_m11 is off by 15 units, the next suspect by 56
   (full length 285). The build rule is "not closest by 2 percentage points".
   Suggest: "In 3 of the 15 it gets right, the free feather is a clear giveaway; in the rest it is close or misleading."
2. **"Shares are of all counted connections in that direction" is false.** Partners without a cell-type name are
   dropped first. 49 displayed percentages would change. Example: IN14A072 hears from IN13B076, shown 29%;
   it is 15 of 64 synapses (23%), 15 of 52 named. The size row drops them too.
   Suggest: "Shares are of connections of 5 or more synapses with partners that have a cell-type name."
3. **"A small ring means no connection there" is false.** 329 values are zero; 131 of them have synapses below the
   5-synapse cut. LPi4b hears from LPT111 through 23 cells, 36 synapses, none above 4, drawn as a ring.
   Suggest: "A small ring means no connection of 5 or more synapses."

## Unfair rounds
With every feather open, a wrong suspect has the smaller mismatch in 3 of 30:

| Cell | Twin | Closer wrong suspects | What the page says after that pick |
|---|---|---|---|
| CB4156 | 6.22 | SMP167 4.47, CB4133 6.17 | SMP167: "No feather favours CB4156 over SMP167. That makes it a real puzzle, not your mistake." CB4133: only a "best clue" |
| IN14A044 | 5.01 | IN14A093 3.59, IN14A076 4.08, IN14A039 4.77 | Only a "best clue"; no admission (seen for IN14A093) |
| DNge014 | 5.32 | DNge175 4.93, DNge016 4.98 | Only a "best clue"; no admission (seen for DNge175) |

- CB4156 is counted among the 10 misses where the clues "point there taken together". The build compares the twin
  only with the computer's pick, not with all suspects.
  Suggest: "...in 10 of the 15 the partner clues together favour it over the computer's pick."
- Suggest a line when the overall fit favours the wrong choice: "Taken together, the feathers fit X better than the published twin."
- 14 feathers across the deck are zero for all four suspects, so they cannot help; three are in CB4156, including its free one.

**The two light-table cells.** IN07B006 is now fair: 2.75 against 3.22 at five clues, 4.36 against 5.50 with all.
IN08A047 is 2.40 against 2.41 at five and 3.72 against 3.90 with all: answerable but very close, and its free
feather favours IN03A064. The page never says it was close.

## Overclaims
- "sends 18% of its signals to", "of what the mystery cell hears": these are synapse shares, not activity.
  Suggest "18% of its counted output connections go to".
- "Measure bodies", "The body is its size": it is a count of connections, not physical size. Suggest "Count connections, costs 10".
- "You beat the computer" on the end screen has no reminder that half the deck was chosen from its misses.
  Picking the smallest mismatch with all feathers open wins 27 of 30 against its 15. Suggest adding:
  "These cells were picked to include many it misses; overall it agrees with 96.4% of published names."
- 96.4% is per cell, so large types weigh most; averaged per type it is 93.0%. Not wrong, worth stating.

## Bugs and presentation
- Thumbnails are drawn at 0.33 px per unit and the mystery at 0.82, so 2.5 times smaller, and nothing says so.
  Suggest "Left halves are shown smaller; fold one to compare."
- Non-zero shares below about 3% of full length are drawn at a 9-unit minimum. Small, undisclosed.
- Card order is fixed per cell, so a repeat after 30 cells has the same letter. The twin is A in 12 of 30 (B 5, C 7, D 6).

## Checked and correct
- All 30 mystery cells are right-side cells with the stated published type; shares match to rounding, sizes to within 0.5.
- The computer's pick and the twin's rank match for all 30, compared against every left-side type. From the saved
  match table: 57,064 of 59,185 = 96.4%. The left side has 11,097 types. The other suspects are its closest
  alternatives, skipping placeholder names.
- 3,776 feather drawings (open, folded, cards) are proportional to the data apart from the minimum, with one scale
  per feather for mystery and choices.
- No answer found in button labels or the page before a pick (the inlined data does hold the answers).
  All 30 cells appear once before any repeat. No console errors.
- The dataset DOI redirects to the publisher and the flyconn link loads.
- "Twin" is explained as a shared published name, possibly wiring-derived, and "either one could be mistaken".

## Not yet checked
- **Possible bug, unconfirmed:** after the last feather is grown, card A gets a pink focus ring that could look like a
  hint. Seen only with scripted clicks; repeat with real mouse clicks.
- The docs' area-mismatch figures for IN07B006 (3.15 against 3.19).
- 96.4% recomputed from wiring for all 59,185 cells (only the 30 were recomputed).
- "Show real cell names" before a pick: whether the names give the answer away.
- Phone sizes, keyboard-only play, screen reader, other browsers, real people. The game has no export to test.
- Scratch scripts to resume from: `/private/tmp/claude-502/s/094113037471/scratchpad/play/nn-researcher/`
  (`check.py`, `check2.py`, `direct.py`, `measure.js`, `deck.js`, `pick.js`).
