# Name That Neuron: one-page design

> Removed on 2026-12-23: the moth quiz. The game is now Catch the fakes ([design](name-that-neuron-rush.md)). Kept as a record.

**Hook.** One brain cell from the right side of a fly. Four suspects from the left side. One is its twin.

**What the player does.** The mystery cell is the right half of a moth: one feather per partner type,
longer = larger share. The player taps one of four left halves; it folds over the mystery so agreement,
shortfall and excess show directly. Each "?" grows one more feather on every wing. Joining the twin
scores 100, minus 10 per clue after the first, and 0 if wrong. Five cells a game. Numbers and real
names are behind "Show the numbers".

**Opponent.** flyconn's partner-profile classifier (ADR-0010), run right side against left side inside
MaleCNS. It sees every partner and picks from every left-side type, but never looks at size.

**What a second go teaches.** The strongest partner is often shared by all near-twins; a weaker,
unusual one tells them apart. The computer is fooled where near-twins share their main partners.

**What a professional keeps (stage 4).** A table of cells whose wiring fits another type better than
their own label, with the partners that say so. Each row is a question for a human, not a correction.

**What could mislead.**
- "Right" means "agrees with the published label". Labels and left/right pairs may themselves have
  been assigned partly from wiring, so agreement can be inflated, and a miss can be a label problem.
- Rounds are chosen: half are computer misses (far more than its real miss rate). The page says so.
- Rounds are filtered for play: with all feathers open the published twin is always the closest fit as
  drawn (by at least 0.1 feather lengths), and feathers none of the four has are dropped. This tilts the
  game towards the player, so beating the computer here is not evidence that people type cells better.
- Experts know the names, so names are hidden by default and partners get nicknames.
- Every score is shown as arithmetic. The classifier's similarity is given as a rank, never a bare number.
- MaleCNS v1.0 only (CC BY 4.0). No FlyWire data; flyconn's published accuracy against FlyWire is a
  different, harder test and is not quoted as this opponent's accuracy.

## Design test with simulated players (2026-12-23)

Six AI personas each saw stills of all three directions (every order once; 9 cells rotated so each
design got each cell twice). Simulated opinions, one underlying model: useful for finding confusion,
not evidence about real people. Canvas: https://claude.ai/artifact/AHd6Y1MHqVhsautLLipaPC

| | Moth | Light table | Flower field |
|---|---|---|---|
| Ranked first | 1 of 6 | 4 of 6 | 1 of 6 |
| Right answers | 15/18 | 14/18 | 17/18 |
| Clear (1-5) | 3.7 | 4.7 | 3.3 |
| Easy (1-5) | 2.5 | 4.2 | 3.0 |
| Fun (1-5) | 3.5 | 2.8 | 3.3 |
| Would play again (1-5) | 3.2 | 3.0 | 2.7 |
| Confidence in picks (1-5) | 2.9 | 4.1 | 3.3 |

Raised repeatedly: candidate thumbnails too small; short petals hide behind the centre; nothing says
what a petal is; judging mirrored lengths is hard. On the light table both misses per player were
the same two cells (IN08A047, IN07B006), picked with the overlay in view.

**Built (owner's pick): the folding moth**, directions 1 and 2 combined. Feathers have the same width
profile whatever their length, because on the light table wider long petals exaggerated big shares: for
IN07B006 at five clues the twin's mismatch is 2.75 against 3.22 for the player's pick by length, but
3.15 against 3.19 by area. IN08A047 is a real near-tie at five clues (2.40 against 2.41) and stays hard.
(Mismatch: summed length differences, each feather scaled to the biggest of the five.)

## Playtest of the moth (2026-12-23)

Three simulated players; reports in `docs/playtests/`. Fixed: repeated presses no longer skip the reveal
or buy extra clues; the reveal's cards are locked and uncovered on phones; three unfair rounds (CB4156,
IN14A044, DNge014) are gone because every round must now be fair; shares, small rings and the free
feather are described correctly; choices are shuffled each time; the first cell has clearly different
shapes; cards and moth have text alternatives. Not built: anything against repetition by game 2.

## Opening for newcomers (2026-12-23)

The owner found the start confusing for a first-time player. The page now opens with four pictures and
one unlosable practice round in everyday words, then leads to the game above, which is unchanged.
"I know this field" on the first screen skips straight to it.

- Claims checked in MaleCNS v1.0: of 147,167 cells with a type and a left or right side, 146,801 (99.8%)
  have a cell of the same type on the other side, hence "nearly every". The hub's "many cells look alike"
  is left out: nothing here measures looks.
- The practice pair (LAL082, neuron 512077) is one cell per side, as are both decoys, so "twin" and "two
  real cells" are literal. It is the first computer hit that is plain to see (`pick_practice`).
- In the story all feathers share one scale, so longer always means more within a colour. In the full
  game each feather has its own scale.

**After the comprehension test** (three simulated readers, all could say what, why and what next; this
finds confusion, it does not show that people enjoy it): one colour in the simple version, three pictures
instead of four, "contact points" instead of "stronger connection", and "some have several" about twins.

**Bridge rounds.** Five easy rounds after practice, one new rule each: hidden feathers, then points (100,
minus 10 per "?"), then the computer. Rounds 4 and 5 add nothing. 15 cells (`pick_simple`), none of them in
the full game: brain cells only, all choices are one-per-side pairs, and with one scale for all feathers
the twin is clearly closest. The computer is wrong in 6 of the 15 by choice; the page says so. Four
feathers start open, the two biggest each way. The full game stays behind "I know this field".

**After an outsider played it to the end** (one simulated player). Round 3 is now chosen by a rule: a cell
that fools the computer, where with the four starting feathers the twin is already at most 1/1.8 as far off
as any other choice, by at least 0.3 feather lengths, and none of its feathers is visibly (5%) too long.
Two cells qualify (CB3433, AVLP404). There is one score, points, for player and computer over the same
rounds (2 to 5); the computer pays nothing for feathers because it always sees them all. The full version
shows real names from the start.
