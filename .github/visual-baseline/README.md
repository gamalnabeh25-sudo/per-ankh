# Visual baselines

Every refresh says what changed and why. A baseline
refreshed to make a failing check green is a gate on paper.

## 2026-12-15 14:57  base c23d0669

initial baselines: eight pages captured from 110ac7ca, the tree that is live

refreshed: kings-073-syty-althany-390.png

## 2026-12-15 15:00  base c23d0669

initial baselines: eight pages captured from 110ac7ca, the tree that is live; each capture verified against a second capture before it is written

refreshed: none changed

## 2026-12-16 19:52  base 392babb2

after the king index and the audio buttons landed on main: museum/hall at 1440 changed 1.95% and the rest of the first screens did not move

refreshed: museum-hall-390.png

## 2026-12-16 19:53  base 392babb2

museum/hall at 1440 is a real change, not a capture race: two captures of the current tree agree, so the baseline follows the page

refreshed: museum-hall-1440.png, sites-1440.png


## what the 16 screenshots cover, and what they do not

Sixteen captures of the **first screen** of eight pages at 390 and 1440. Anything
below the first screen, and anything inside a closed panel, is out of scope: the
king index on the home page lives in a `section.content-section` with
`display:none`, so it is invisible to this gate. A run that reports 16 identical
screenshots means the first screens did not move, not that the site did not.

## 2026-12-16 19:52  museum/hall at 1440 changed 1.95%, and it is intended

The night batch corrected the measured numbers on the hall page: the Khufu
height 146.46 m -> 146.59 m, the ground grid 25 m -> 50 m, and the page-number
ranges were wrapped in dir="ltr" so they read in order (bc71d67f, 549a367e).
Two captures of the same tree agree, so this is the page changing, not the
capture racing. `sites` at 1440 also moved, under the 0.5% threshold.
## 2026-12-17 00:31  base cbe097ca

after the 16 Dec midnight batch (audio wiring): first screens re-measured on b6f37cd1

refreshed: none changed

## 2026-12-17 00:32  base cbe097ca

same batch, desktop width: 0 or small changes expected after the audio wiring

refreshed: none changed

