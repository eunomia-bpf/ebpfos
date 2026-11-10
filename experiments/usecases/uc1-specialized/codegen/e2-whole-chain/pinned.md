# Pinning the guest removes both spreads

## The question

The previous report left two effects unexplained: the host flips an execution
between 164-165 and 185-186 ms, and the compiled arms sit on their own levels
above that. The host runs the `powersave` governor with cores reading 0.8 to
3.2 GHz at one instant, its P-cores (0-7) top out at 3.2 GHz and its E-cores
at 2.4 GHz, and the four vCPUs are unpinned. If the fast/slow flip is a
placement effect, pinning the guest to one kind of core should remove it.

`SPECIAL_CPUSET=0-3` wraps each boot in `taskset`, restricting the whole QEMU
process to four P-cores. Nothing else changes: same images, same packages,
same workload, five cycles of three arms.

## Result: both spreads collapse

| Arm, selected stage | Unpinned fast/n | Unpinned median | Unpinned max | Pinned fast/n | Pinned median | Pinned max |
|---|---:|---:|---:|---:|---:|---:|
| Matched stock | 13/15 | 164.6 ms | 186.5 | **15/15** | 164.5 ms | 165.0 |
| Generic | 0/15 | 195.3 ms | 196.1 | **0/15** | **181.1 ms** | **181.6** |
| Specialized | 7/15 | 185.0 ms | 200.6 | **15/15** | 172.5 ms | **175.3** |
| Specialized, before publication | 11/15 | 164.2 ms | 189.3 | 14/15 | 164.2 ms | 178.4 |

Every slow execution disappears from the selected stage. Stock's maximum
drops from 186.5 to 165.0 ms, generic's from 196.1 to 181.6, specialized's
from 200.6 to 175.3. The two compiled arms keep their order against stock and
against each other; only their scatter is gone.

So the flip is a placement effect, and the two effects the previous report
separated are one cause seen twice: an execution that lands on a core running
at a low frequency takes longer, and a longer body spends more time in that
condition, which is why generic sat in the slow band in every unpinned boot
while stock usually did not.

## The ratio, pinned

| Comparison, five pinned pairs | Ratio | Range |
|---|---:|---:|
| Specialized / matched stock, elapsed | **1.0482** | **[1.0474, 1.0502]** |
| Generic / matched stock, elapsed | 1.1017 | [1.0984, 1.1023] |

Compare the unpinned range of 1.0151 to 1.1501 over twenty-five pairs.
Pinned, the same comparison spans 0.0028 instead of 0.135, and the median
moves from 1.0512 to 1.0482. The two figures agree within 0.3%: **the spread
was placement, the median was not.**

This is also the cleaner measurement of the two. The five pinned pairs lie
within 0.3% of each other, so 1.0482 is a firmer number than any median drawn
from the unpinned cohorts, and it says the same thing: the specialized chain
is about 5% slower than stock, not faster.

## What remains

`generic` still has no fast execution: 181.1 to 181.6 ms pinned, against
164.5 for stock. That is a 10% body cost, uniform, and the `before` rows show
it too (164.2 ms, unchanged from unpinned). Pinning makes it measurable
rather than noisy; it does not remove it.

## Limits

- One pinned cohort, five pairs. It is tight enough that a second cohort
  would mostly confirm the interval rather than move the median.
- Four P-cores out of 24: the guest has four vCPUs, so this is one vCPU per
  core with no sharing, which the unpinned case does not guarantee.
- Pinning is a measurement control, not a proposed deployment: the brief asks
  for the ratio on the tree's isolation configuration as it runs.

## Evidence

`TREE/raw/specialization/measure/pin-20261110/` beside `os5-20261110`, each
boot recording its cpuset in `cpuset.txt`. Queue job 305 at 409edcd9b4.
