# The target ratio, on twenty-five pairs

## The number

The tightest measurement comes first, because it is the one to quote when a
single figure is wanted. With the guest pinned to four P-cores, which removes
the host's placement noise ([pinned.md](pinned.md)), the ratio is

| Comparison, ten pinned pairs | Ratio | Range |
|---|---:|---:|
| Specialized / matched stock, elapsed | **1.0483** | **[1.0462, 1.0502]** |

Two cohorts of five, 1.0482 and 1.0484; the unpinned cohorts agree with the
median to 0.3% while spanning about forty times as much. [pinned2.md](pinned2.md)
has the replication. Either way the specialized path is about 5% slower than stock.

A bound worth having beside it: the chain pays 7.6 ns per call more than
stock, of which 2.7 ns is the entry windows that make it replaceable at all.
Removing those entirely would still leave 1.0312 ([headroom.md](headroom.md) has the
arithmetic), so the body itself has to get about 3% cheaper for this
comparison to reach 1.0.

The unpinned measurement follows, because it is what the tree's isolation
configuration produces as it runs.

| Sample | Ratio (specialized / matched stock, elapsed) | Range | Stock faster |
|---|---:|---:|---:|
| Cohort `os-20261110`, five pairs | 1.0512 | [1.0487, 1.1446] | 5/5 |
| Cohort `os2-20261110`, five pairs | 1.1393 | [1.0159, 1.1427] | 5/5 |
| Cohort `os3-20261110`, five pairs | 1.0476 | [1.0151, 1.0609] | 5/5 |
| Cohort `os4-20261110`, five pairs | 1.0496 | [1.0474, 1.1434] | 5/5 |
| Cohort `os5-20261110`, five pairs | 1.0583 | [1.0464, 1.1501] | 5/5 |
| **Twenty-five pairs pooled** | **1.0512** | **[1.0151, 1.1501]** | **25/25** |
| Twenty pairs, process CPU time | 1.1250 | [1.0000, 1.2000] | 20/20 |

**The specialized path is slower than stock in every pair of all four
cohorts, and the pooled median is 1.0512.** Four of the five cohort medians
sit within 0.4% of each other (1.0512, 1.0476, 1.0496, 1.0583); one, `os2-20261110`,
measured 1.1393 because most of its boots ran in the machine's slow state,
which the next section shows. So the two-cohort figure of 1.1053 was an
artefact of one cohort's boot states, and two further cohorts, run to test it,
pulled the pooled median back to 1.05.

## The spread is a state of the machine

Every pair's stock cell is 164 to 165 ms except one, and the compiled arms'
cells cluster the same way, which is what first looked like an image effect.

| Arm, twenty boots | Median | Min | Max |
|---|---:|---:|---:|
| Matched stock | 164.6 ms | 164.1 | 184.9 |
| Generic | 195.5 ms | 181.1 | 196.3 |
| Specialized | 173.6 ms | 172.2 | 188.8 |

After publication the compiled arms do not move smoothly: generic sits at 181
or 196 ms and specialized at 172 or 188 ms, two values with nothing between,
and one boot's cycles land in both. That is the same split the stock cells
show when a boot is slow, and the next section shows it is the boot's.

Process CPU time shows no such split: 1.1250 [1.0000, 1.2000] over the same
twenty pairs, per-cohort medians 1.1333, 1.1333, 1.0625 and 1.1250, not
bimodal, though its resolution is the workload's 0.01 s `getrusage` tick.
Elapsed time carries the state; CPU time carries the work.

That is why the cohort medians differ by 9%: a cohort's five boots can land
mostly in one state. The ratio's spread is therefore not a confidence
interval around 1.05; it is the range the same image produces depending on
which state its boots reach. The honest statement is **1.0512 pooled, with
individual pairs from 1.0151 to 1.1446**, and that the upper end is the slow
state rather than host noise.

The state belongs to the boot, not to the image, and each boot carries its
own probe of it: every compiled boot runs the same workload *before*
publication, when the Native body is still in place. Grouped by that probe,
the two values 164.5 and 185.1 ms appear in all three arms, including stock,
which loads no compiled body at all; and a boot whose pre-publication stage
is fast measures 173.4 ms after publication against 187.7 ms when it is slow.
So the states are the machine's, and the ratio, being paired within a boot,
already divides them out. [modes.md](modes.md) has the tables. What changes
the machine's state was not found; the boots record neither the guest's
vCPU-to-host-CPU mapping nor the host's load.

## What the number is and is not

- It is the whole operation as the workload performs it: 1,048,576
  `pread(fd, buf, 64, 0)` calls on a long-lived descriptor to a hot tmpfs file,
  each byte-checked, on four vCPUs with `pti=off`, against the matched stock
  kernel the isolation tree builds from its own configuration (`-Os`, Clang18
  full LTO, `.config` identical apart from `CONFIG_PAHOLE_VERSION`,
  `CONFIG_BPF_STACK_SHIFT` and the `CONFIG_EBPFOS*` family).
- It is not a verified-tier result: the body loads and publishes at `trusted`,
  and the ordinary verifier refuses it with `unreachable insn`, -22, in every
  boot.
- It is not attributable to the transform. Specialized against its own generic
  arm is 0.9507 [0.9443, 0.9540] over the ten pinned pairs, so the
  constant-field substitution is worth about 5%; the gap to stock is the
  image's cost, attributed at instruction level in `cost-analysis.md`,
  `bodygrowth.md` and `spills.md`, with the transform's own value in
  `transform-value.md`.
- The second stock line, unmodified upstream at the upstream default `-O2`, is
  1.1028 [1.1013, 1.1994] against the specialized arm.

## Method

Five cohorts from `measure.py pairs` through queue jobs 273, 293, 298, 300 and 303,
each: `special-prepare` then five alternating cycles of matched stock, generic
and specialized, three repetitions per stage per boot. Every compiled boot
requires three publication receipts with `attempted`, `published` and
`restored` true and exit status 0; all forty compiled boots satisfied that.
All five cohorts boot the same two images and the same prepared object
(program id 8, target BTF id 38049, object sha1 `ef53f860...`), checked from
the boots' own records. `pool.py` recomputes each cohort and the pool from the
raw `measure.csv` files.

## Evidence

`TREE/raw/specialization/measure/{os,os2,os3,os4,os5}-20261110/`;
`pool-elapsed_ns.json` and `pool-cpu_s.json` here. Queue jobs 273, 293, 298, 300, 303.
