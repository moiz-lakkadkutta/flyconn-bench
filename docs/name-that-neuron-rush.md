# Catch the fakes

2026-12-23. Built after the owner said of `next.html`: "nice for someone who knows what is going on, for a game ther ahs
to be reward, thrill". It began as `rush.html` and is now `index.html`; the two older pages are gone. Build it with `flyconn-bench game`.

**The game.** Butterflies fly up. Matching wings are real, two different wings are a fake. Tap the fake before it
escapes. 60 seconds, three lives. Tapping a real one or losing a fake costs a life. Catching late pays double or triple,
a streak pays up to five times. Catches are pinned in a collection. The brain cells are revealed after the run.

**What is real.** Each wing is one MaleCNS v1.0 cell, drawn from eight kinds of partner. It shows connections, **not the
cell's shape**, and the page says so. 1,211 look-alike pairs give 2,422 fakes and 1,309 matching butterflies.

**Difficulty is a number:** fold one wing onto the other, blur slightly, and take the share that does not overlap.
Matching ones are at most 0.09, fakes at least 0.44, nothing in between is used. A run goes from about 0.8 to 0.5.
The blur came from testing. I judged sheets of 24 butterflies, hard fakes mixed with matching ones, at phone size and
before seeing the key: 20, 23, 23 and 20 right with the plain area difference, then **24 of 24** twice
with the blur, the second time on the final build. Those
were still pictures with no clock, judged by an AI.

**Golden butterflies.** 4 suspected swaps and 8 pairs that only look odd, unmarked. After the run the page shows both ways
round and asks which belongs. It never says right or wrong. (2026-12-29: MaleCNS v1.0.1 confirms none of the seven
suspected swaps and merges SMP555 with SMP556; see [the list](name-that-neuron-next.md).) Answers are stored on the device only, so **today they are
useful to nobody**. They could be if many people's blind answers were collected, which needs consent and the owner's
decision. Changed from the brief: the question waits until the run is over, because a calm question kills a rush.

**Pace.** Simulated players, 300 runs each at 390x844. The reaction times and error rates are my assumptions.

| Player | Median run | Middle 80% of scores |
|---|---|---|
| Slow | 32 s | 140 to 400 |
| Careful | 43 s | 220 to 750 |
| Quick | 52 s | 350 to 1,200 |

Played by a script with the careful player's timing, in real time in a browser: 43 s and 520 points at 390x844
([video](playtests/rush-390x844.mp4)), 43 s and 430 points at 1280x800 ([video](playtests/rush-1280x800.mp4)). The page
answered every tap within 2 ms, before drawing, at 60 frames a second. Almost nobody in the simulation lasts the full
minute, so that stays a goal.

**What is still dull.**

1. It is one action for the whole run. Speed and streaks carry it; there is no new trick at 30 seconds.
2. The collection is large but thin. Pins have no names or stories, and 2,422 is too many to finish.
3. Most runs end because a fake slips by, which is quieter than a mistake you made yourself.
4. The first 15 seconds are slow once you know the game.

**Would I play again?** I think a run or two more for the score, but I watched recordings of a script; I did not feel it.
Only a person can say whether it thrills. Not tested: real people, a real phone, sound by ear, a screen reader.
