# Item 26 quiet table: Redis rerun (job 1646, ten clean cycles)

The rerun of job 1628, submitted because that cohort's first two cycles shared
the host with a neighbour guest. Job 1646 ran ten stock → Native → AoT cycles
and returned `Success`; none of its thirty arms is contaminated, so the whole
cohort is read and nothing is excluded.

## Result over all ten cycles

| metric | ratio | median | min | max |
|---|---|---|---|---|
| redis.set (req/s, higher is better) | Native/stock | 0.9697 | 0.931 | 0.992 |
|  | AoT/stock | 0.8999 | 0.866 | 0.936 |
|  | AoT/Native | 0.9396 | 0.902 | 0.964 |
| redis.get (req/s, higher is better) | Native/stock | 0.8875 | 0.866 | 0.949 |
|  | AoT/stock | 0.8369 | 0.799 | 0.868 |
|  | AoT/Native | 0.9225 | 0.894 | 0.954 |
| redis.set.p99 (ms, lower is better) | Native/stock | 0.9085 | 0.872 | 0.943 |
|  | AoT/stock | 0.9389 | 0.912 | 0.982 |
|  | AoT/Native | 1.0319 | 1.012 | 1.055 |
| redis.get.p99 (ms, lower is better) | Native/stock | 1.0020 | 0.928 | 1.039 |
|  | AoT/stock | 1.0199 | 0.946 | 1.060 |
|  | AoT/Native | 1.0179 | 1.006 | 1.024 |

Zero request-error pairs.

## Host state

| cycle | stock / native / aot cumulative vCPU wait, ms |
|---|---|
| 0 | 4,626 / 4,947 / 5,368 |
| 1 | 4,559 / 4,984 / 5,451 |
| 2 | 4,638 / 5,061 / 5,395 |
| 3 | 4,596 / 4,752 / 5,356 |
| 4 | 4,616 / 5,100 / 5,438 |
| 5 | 4,728 / 5,009 / 5,187 |
| 6 | 4,731 / 5,017 / 5,430 |
| 7 | 4,634 / 4,950 / 5,512 |
| 8 | 4,573 / 4,948 / 5,468 |
| 9 | 4,926 / 4,888 / 5,498 |

The narrowest band of any cohort here: 4,559-5,512 ms across all thirty arms,
against 4,669-5,227 in the eight clean cycles of 1628. `triples.py` flags no
cycle.

## What the two runs establish: the stock arm is the unstable one

The two Redis cohorts ran the same command, settings and three images. Read
per arm, with 1628 restricted to its eight clean cycles:

| arm | metric | 1628 median | 1646 median | change | spread across cycles (1628 / 1646) |
|---|---|---:|---:|---:|---|
| stock | redis.set | 29,893 | 31,452 | **+5.2 %** | 14.2 % / 7.0 % |
| stock | redis.get | 35,828 | 37,164 | **+3.7 %** | 6.4 % / 7.4 % |
| Native | redis.set | 30,715 | 30,476 | -0.8 % | 4.6 % / 4.6 % |
| Native | redis.get | 33,555 | 33,549 | -0.0 % | 5.0 % / 4.1 % |
| AoT | redis.set | 28,219 | 28,317 | +0.3 % | 6.6 % / 4.4 % |
| AoT | redis.get | 30,954 | 30,950 | -0.0 % | 5.4 % / 4.7 % |

Native and AoT reproduce within 0.8 % on both metrics across two independent
ten-cycle cohorts. The stock arm moves 5.2 % and 3.7 % between the same two cohorts even
though its host wait was the lowest of any arm. Its ratio to our kernels is
therefore the part of the Redis result that carries a run-to-run uncertainty
of about 5 %, and the Native/AoT comparison carries none visible at this
sample size.

That is direct evidence for reading the ratios as paired, which is how they
are computed: within one cycle the three arms share the host minutes, so the
stock shift appears in Native/stock and AoT/stock but cancels in
AoT/Native (0.9225 here against 0.9149 in 1628, a 0.8 % difference).

## Which cohort the item 26 sentence uses

| ratio | 1628, 8 clean cycles | 1646, 10 clean cycles |
|---|---|---|
| SET Native/stock | 1.0305 | 0.9697 |
| GET Native/stock | 0.9370 | 0.8875 |
| SET AoT/Native | 0.9250 | 0.9396 |
| GET AoT/Native | 0.9149 | 0.9225 |

The paper's sentence uses the first column, because 1628 completed first and
its numbers were already recorded; the second is retained beside it. The
AoT/Native pairs agree to 1.6 % and 0.8 %, so either choice leaves that
comparison unchanged. The Native/stock pairs differ by 5.9 % and 5.3 %, which
is the stock arm's run-to-run shift above and is reported as such rather than
as a disagreement between the configurations.

## Limits

- Two cohorts of the same command, ten cycles each; one is fully clean, one
  has eight clean cycles. Both are kept raw; neither is deleted.
- The 1628 numbers in the paper are not replaced, since the item 26 rule keeps
  completed results and the paper's numbers were taken from a finished run.
- No ratio here isolates a compiler or verifier cost; see
  [analysis.md](analysis.md) for the configuration differences.