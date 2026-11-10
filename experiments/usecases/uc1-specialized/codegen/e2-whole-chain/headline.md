# The target ratio, on fifteen pairs

## The number

| Sample | Ratio (specialized / matched stock, elapsed) | Range | Stock faster |
|---|---:|---:|---:|
| Cohort `os-20261110`, five pairs | 1.0512 | [1.0487, 1.1446] | 5/5 |
| Cohort `os2-20261110`, five pairs | 1.1393 | [1.0159, 1.1427] | 5/5 |
| Cohort `os3-20261110`, five pairs | 1.0476 | [1.0151, 1.0609] | 5/5 |
| **Fifteen pairs pooled** | **1.0512** | **[1.0151, 1.1446]** | **15/15** |
| Fifteen pairs, process CPU time | 1.1250 | [1.0000, 1.2000] | 15/15 |

**The specialized path is slower than stock in every pair of all three
cohorts, and the pooled median is 1.05.** A third cohort was run to test
whether the first had simply landed low; it landed at 1.0476, within 0.4% of
the first and 8.5% below the second. So the earlier reading of the two-cohort
data was wrong in its reason: `os-20261110` was not an outlier that happened
to be low, and `os2-20261110` is the cohort that ran in a different state. The pooled median
returned to 1.0512, the value the first cohort alone gave.

## The spread is a state of the machine

Every pair's stock cell is 164 to 165 ms except one, and the compiled arms'
cells cluster the same way, which is what first looked like an image effect.

| Arm, fifteen boots | Median | Min | Max | Spread |
|---|---:|---:|---:|---:|
| Matched stock | 164.7 ms | 164.1 | 184.9 | 12.6% |
| Generic | 181.8 ms | 181.1 | 196.3 | 8.4% |
| Specialized | 174.1 ms | 172.3 | 188.8 | 9.5% |

After publication the compiled arms do not move smoothly: generic sits at 181
or 196 ms and specialized at 172 or 188 ms, two values with nothing between,
and one boot's cycles land in both. That is the same split the stock cells
show when a boot is slow, and the next section shows it is the boot's.

Process CPU time shows no such split: 1.1250 [1.0000, 1.2000] over the same
fifteen pairs, per-cohort medians 1.1333, 1.1333 and 1.0625, monotone rather
than bimodal, though its resolution is the workload's 0.01 s `getrusage`
tick. Elapsed time carries the state; CPU time carries the work.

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
  arm is 0.9532 in the first cohort, so the constant-field substitution helps;
  the gap to stock is the image's cost, attributed at instruction level in
  `cost-analysis.md` and `bodygrowth.md`.
- The second stock line, unmodified upstream at the upstream default `-O2`, is
  1.1028 [1.1013, 1.1994] against the specialized arm.

## Method

Three cohorts from `measure.py pairs` through queue jobs 273, 293 and 298,
each: `special-prepare` then five alternating cycles of matched stock, generic
and specialized, three repetitions per stage per boot. Every compiled boot
requires three publication receipts with `attempted`, `published` and
`restored` true and exit status 0; all thirty compiled boots satisfied that.
All three cohorts boot the same two images and the same prepared object
(program id 8, target BTF id 38049, object sha1 `ef53f860...`), checked from
the boots' own records. `pool.py` recomputes each cohort and the pool from the
raw `measure.csv` files.

## Evidence

`TREE/raw/specialization/measure/{os-20261110,os2-20261110,os3-20261110}/`;
`pool-elapsed_ns.json` and `pool-cpu_s.json` here. Queue jobs 273, 293, 298.
