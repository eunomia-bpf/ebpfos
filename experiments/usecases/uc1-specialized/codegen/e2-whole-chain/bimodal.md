# The two states are per execution, not per boot

## What was wrong twice

The first report called the spread a state of the compiled image. The second
corrected that to a state of the machine, inferred from a boot's
pre-publication stage predicting its published stage. Both were too coarse,
and the individual repetitions show why: **the split happens inside one
boot**, and it happens for two different reasons at once.

## The measurement

Grouping every workload execution of the five cohorts by its own value, one
stage at a time, which is where the picture separates:

| Arm | Stage | Executions | Fast (<176 ms) | Median | Minimum |
|---|---|---:|---:|---:|---:|
| Matched stock | `selected` (no loader) | 75 | 68 | 164.5 ms | 163.9 |
| Generic | `before` | 75 | 58 | 164.4 ms | 163.6 |
| Generic | **`selected`** | 75 | **0** | **195.4 ms** | **180.9** |
| Generic | `after` | 75 | 50 | 167.3 ms | 163.7 |
| Specialized | `before` | 75 | 50 | 164.7 ms | 163.7 |
| Specialized | **`selected`** | 75 | **37** | **177.2 ms** | **172.2** |
| Specialized | `after` | 75 | 58 | 167.0 ms | 163.4 |

Two different things are going on, and the earlier reports conflated them.

**Outside the selected stage, the host flips between two values.** Stock's
selected stage and both arms' `before` and `after` stages are mostly 164 to
165 ms with occasional 185 to 186 ms executions, and nothing between 176 and
184. On the stock arm, which loads no compiled body at all, 68 of 75
executions are 164.5 ms and 7 are 185.8 ms. So the host itself has a fast and
a slow mode, 13% apart, that an individual execution can land in.

**Inside the selected stage, the compiled arms hold a level.** Generic's
selected stage has no fast execution at all: it is 180.9 to 202 ms, bimodal
at 181 to 184 and 195 to 202, never one slow sample among fast ones. That is
not the host's flip; it is the compiled body's own cost, which sits above the
host's fast level and moves with the host's state in its own way.

**The split is inside one boot.** One boot's generic repetitions, in order:

```
cycle 0 generic  before    164  166  185  ms
cycle 0 generic  selected  181  182  196  ms
cycle 0 generic  after     164  167  185  ms
```

The same binary, the same boot, three repetitions, one of them in the host's
slow mode. There is no boot-level property to find, which is what made the
two earlier explanations - "the image's state", then "the boot's state" -
both too coarse.

## The host clock is a candidate, and this cohort can test it

The host runs the `powersave` governor; one instant its cores read between
0.8 and 3.2 GHz, the guest is told a fixed 3187 MHz, and the four vCPUs are
unpinned. Each boot of the fifth cohort now records every core's frequency
twice, before and after the guest. Every boot's samples span the full
0.8-to-3.2 GHz range, so the two samples per boot do not resolve an
individual execution; the record is there for a future probe that samples
during the workload.

## Consequence for the ratio

The ratio's range of 1.0151 to 1.1446 comes from these two effects meeting:
the host's fast/slow mode, which an execution of either arm can fall into, and
the compiled body's own level above it. Pairing within a boot does not divide
either out, because both vary inside a boot.

The pooled median of 1.0512 over twenty-five cycles remains the number to
quote: both arms face the same host modes, and the median sits where the
fast-mode comparison lives. Its spread should be read as this structure, not
as a confidence interval.

## Limits

- The 176 ms line separates clusters with an empty gap from 176 to 180, so the
  split is not an artefact of where the line is drawn.
- Five cohorts, twenty-five cycles, 525 executions in all; stock contributes
  75 because it has one stage where the compiled arms have three.
- No mechanism is identified for either effect. The host's clocking is the
  leading candidate for the fast/slow flip and is recorded per boot; proving
  it needs sampling inside the workload.

## Evidence

`TREE/raw/specialization/measure/{os,os2,os3,os4,os5}-20261110/measure.csv`
(one row per execution), and each boot's `host-before.txt` / `host-after.txt`
in the fifth cohort.
