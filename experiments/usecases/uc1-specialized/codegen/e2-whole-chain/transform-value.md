# What the transform is worth, measured without placement noise

## Why this comparison needed redoing

The constant-field substitution's own contribution has been reported as
"0.9532 against its own generic arm", from the first unpinned cohort of five
pairs. That cohort carried the host's placement noise, which `pinned.md` showed
flips individual executions between 164 and 186 ms. A 5% effect measured
against a 13% noise term is worth redoing where the noise is gone.

## Result, ten pinned pairs

| Comparison | `pin-20261110` | `pin2-20261110` | Pooled |
|-|-:|-:|-:|
| Specialized / generic, elapsed | 0.9526 | 0.9488 | **0.9507** |
| Range | [0.9508, 0.9540] | [0.9443, 0.9499] | [0.9443, 0.9540] |

All ten pairs lie between 0.9443 and 0.9540, and the two cohorts' medians
differ by 0.4%. Against the earlier unpinned figure of 0.9532 [0.8791,
1.0383], the central value moved by 0.3% while the range shrank from 0.16
wide to 0.0097 - seventeen times narrower.

So the substitution is worth **about 5%** on this workload, and that is now a
firm number rather than a median over pairs that spanned from 12% faster to 4%
slower.

## What it buys and what it costs

The generic arm is the same private chain, same publication, same cgroup, with
the substitution removed. Both are compiled bodies, so both pay the same entry
windows and the same eleven-register spilling. The difference between them is
the transform alone: one constant-field load and the branches that depend on
it, per call.

Sizing it: pinned, stock's cell is 164.5 ms for 1,048,576 calls, 156.9 ns
each, and the generic arm's 181.1 ms is 172.7 ns. A 5% saving on the
specialized side is about 8 ns per call, and a devirtualised indirect call
plus its dependent branches per syscall is the right order for that.

## What this does not change

The chain is still 1.0483 slower than stock. The transform's 5% does not
reach the image's cost - entry windows plus spills - which is why the ratio
sits where it does. That is the tension the whole experiment documents: the
transform works and the image it needs costs slightly more than the transform
saves.

## Evidence

`TREE/raw/specialization/measure/{pin,pin2}-20261110/measure.csv`; recompute
with `pool.py` or the same per-cycle median over `arm == generic` against
`arm == specialized` at stage `selected`.
