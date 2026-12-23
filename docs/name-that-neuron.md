# Name That Neuron: one-page design

**Hook.** One brain cell from the right side of a fly. Four suspects from the left side. One is its twin.

**What the player does.** Each cell is drawn as a flower: one petal per partner, longer petal = larger
share of its connections. The player asks questions (who does it talk to, who talks to it, any
unusual contacts, how big is it). Every answer grows the same petal on all five flowers. Naming the
twin scores 100, minus 10 per clue after the first, and 0 if wrong. Five cells a game.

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
- Rounds are filtered for play: a miss needs a clue favouring the recorded answer (in 10 of 15, the
  partner clues together), and 12 of 15 hits need more than the free clue. This tilts the game towards
  the player, so beating the computer here is not evidence that people type cells better.
- Experts know the names, so names are hidden by default and partners get nicknames.
- Every score is shown as arithmetic. The classifier's similarity is given as a rank, never a bare number.
- MaleCNS v1.0 only (CC BY 4.0). No FlyWire data; flyconn's published accuracy against FlyWire is a
  different, harder test and is not quoted as this opponent's accuracy.
