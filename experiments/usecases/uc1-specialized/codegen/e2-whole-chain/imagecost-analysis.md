# The compiled image's own cost, on current images

## Question

The audit of 2026-11-09 reported the compiled image at 1.18 times Native for
a read and 2.11 for fork, from a cohort two days old. Every later result in
this lane is measured against that image, so the figure needs to be current.
This re-measures the same three workload cases on the images the tree holds
now, with no policy attached.

## Setup

Ten boots, five per arm, alternating. `aot` is `inputs/aot.bzImage`
(5,465,088 bytes, built 14:47Z) and `native` is `inputs/native.bzImage`
(4,342,784 bytes, 14:00Z), both from the current isolation tree. Nothing is
published: this is image cost, not selection cost.

Each boot runs three unchanged workload cases: one million hot 64-byte preads
on a tmpfs descriptor, one million hot `newfstatat` on the same file, and one
thousand raw fork-to-first-`getpid` sequences. All ten controllers returned 0
and every case's own checks passed (1,048,584 for the two file cases, 3,075
over 1,024 forks).

## Results

Paired aot/native, per-boot ratio then median over five pairs.

| Case | Median | Range | Pairs where the compiled image is slower |
|---|---:|---:|---:|
| Hot pread, elapsed | 1.1169 | [0.9892, 1.2455] | 4/5 |
| Hot pread, process CPU time | 1.1333 | [1.0000, 1.2667] | 4/5 |
| Hot stat, elapsed | 1.1798 | [1.1768, 1.2518] | 5/5 |
| Hot stat, process CPU time | 1.2069 | [1.1667, 1.2759] | 5/5 |
| Raw fork, elapsed | 1.9257 | [1.2167, 2.4637] | 5/5 |
| Raw fork, process CPU time | 1.8000 | [1.0000, 2.3333] | 4/5 |

Group medians over the five boots: hot pread 183.5 ms compiled against
164.0 ms Native, hot stat 360.0 against 304.3, fork 57.8 against 39.2.

## What changed and what did not

Fork's overhead moved from the audit's 2.11 to 1.93 and read's from 1.18 to
1.12, both in the direction the private-copy reduction predicts (40.9 MB to
14.0 MB of code between 11-09 and 11-10). Stat is now the widest of the three
short paths at 1.18, tighter than the others: all five pairs above 1.17. The
spread on read and fork is wide enough that the medians, not the extrema, are
the numbers to quote.

Three different comparisons are in play in this experiment directory and they
must not be mixed:

1. **1.0512** is this lane's target: the *private pread chain published over
   the Native image*, against matched stock. Its baseline image is Native.
2. **1.1169 / 1.1798 / 1.9257** are the *whole compiled image* against
   Native, measured here with no policy.
3. **1.1028** is the private chain against ordinary `-O2` stock.

The private chain is cheaper than the whole compiled image because it replaces
one call chain, not every body; the fork figure is wide because fork reaches
most of the image.

## Limits

- Shared host, five pairs. Fork's range spans 1.22 to 2.46, so its median is
  a coarse figure; the direction is firm, the magnitude is not.
- Instruction totals per boot are retained in each boot directory but are not
  used here, because they include boot and, for `aot`, admission work.
- This is an image-cost measurement only. The instruction-class attribution
  for the read path is in `analysis.md`; fork has not been attributed the same
  way, and the earlier report says so.

## Evidence

`TREE/raw/specialization/imagecost/ic-20261110/`: `imagecost.csv` (30 rows),
`imagecost-summary.csv`, `imagecost-pairs.csv`, and ten boot directories
with `rows.json`, `instructions.txt`, `launch.sh` and the guest outputs.
Harness `measure4.py`; tree targets `special-imagecost` and
`special-imagecost-summary`. Queue job 289 at 87f142466d.
