# The target ratio, on ten pairs

## The number

The brief asks for one paired ratio of the compiler-specialized long-lived
descriptor hot-cache `pread` path against stock Linux, on real KVM boots,
reported with its spread.

| Sample | Ratio (specialized / matched stock, elapsed) | Range | Stock faster |
|---|---:|---:|---:|
| Cohort `os-20261110`, five pairs | 1.0512 | [1.0487, 1.1446] | 5/5 |
| Cohort `os2-20261110`, five pairs | 1.1393 | [1.0159, 1.1427] | 5/5 |
| **Ten pairs pooled** | **1.1053** | **[1.0159, 1.1446]** | **10/10** |
| Ten pairs, process CPU time | 1.1333 | [1.0625, 1.2000] | 10/10 |
| Ten pairs, generic arm / stock | 1.1292 | [1.0991, 1.1932] | 10/10 |

**The specialized path does not beat stock: it is slower in every pair of both
cohorts.** The single-cohort figure of 1.0512 understated it; the second
cohort measured 1.1393 and the pooled median is 1.1053. The two cohorts are
independent runs of the same command under different run names, five
alternating boots each, on the same images and packages.

What the specialization still does is help against its own baseline: the
generic arm, which is the identical private chain without the constant-field
substitution, is 1.1292 over the same ten pairs. Published specialized over
its own generic arm is 0.9532 in the first cohort, 4/5 pairs faster. So the
transform removes work and the image it runs in gives more back.

## Why the two cohorts differ

They share images, packages and workload; they differ in when they ran. The
first has three pairs at 1.049 to 1.051 and two at 1.137 and 1.145. The
second has eight of its ten boot medians between 1.015 and 1.143 with no tight
cluster. A pooled median over ten is the figure to quote, and the first
cohort's 1.0512 should be described as one sample that happened to land low
rather than as the result.

Process CPU time is steadier than elapsed time - 1.1333 in both cohorts
separately and pooled - because it excludes the host's scheduling noise. That
makes 1.13 the firmer statement of the two.

## What the number is and is not

- It is the whole operation, as the workload performs it: 1,048,576
  `pread(fd, buf, 64, 0)` calls on a long-lived descriptor to a hot tmpfs file,
  each byte-checked, timed by the workload's own clock on the same four-vCPU
  guest configuration and the same matched stock kernel the isolation tree
  builds from its own configuration (`-Os`, Clang18 full LTO, `.config`
  identical apart from `CONFIG_PAHOLE_VERSION`, `CONFIG_BPF_STACK_SHIFT` and
  the `CONFIG_EBPFOS*` family).
- It is not a verified-tier result. The body loads and publishes in the
  `trusted` tier; the ordinary verifier refuses it (`unreachable insn`, -22) in
  every boot, as the earlier report records. Performance and verification are
  separate results, and this is the performance one.
- It is not attributable to the transform. The transform's own contribution
  is the specialized-versus-generic comparison, which is favourable; the gap
  to stock is the image's cost, attributed at instruction level in
  `cost-analysis.md`: the bodies grow (`vfs_read` 116 to 181 instructions),
  the entry windows cost 2.7 ns per call, and fork additionally pays for
  absolute addresses.

## The two cohorts booted the same artifacts

Pooling is only sound if both ran the same kernel and the same candidate, so it
is checked from the boots' own records rather than assumed. Both cohorts name
the same two image paths; each `00-specialized` boot reports program id 8,
target BTF id 38049, tier `trusted` and the same `-22` verifier refusal; and
both point at the same prepared object (sha1 `ef53f860...`, mtime 01:44Z for
both). Job 293 did not rerun `special-prepare`, so nothing was rebuilt between
the cohorts. The compressed publication receipts differ in bytes only through
their timestamps.

## Method

Both cohorts come from `measure.py pairs` through queue job 273 and job 293,
each: `special-prepare` then five alternating cycles of matched stock, generic
and specialized, three repetitions of each workload stage per boot (before
publication, under the loader, after restoration). Every compiled boot
requires three publication receipts with `attempted`, `published` and
`restored` true and exit status 0; all twenty compiled boots across the two
cohorts satisfied that, sixty receipts in total.
`pool.py` recomputes both cohorts and the pooled sample from the raw
`measure.csv` files, so the pooled figure is reproducible from the evidence.

## Evidence

`TREE/raw/specialization/measure/{os-20261110,os2-20261110}/` hold the two
cohorts; `measure-summary.csv`, `measure-pairs.csv` and `pool-elapsed_ns.json`
/ `pool-cpu_s.json` sit beside them and are copied here as
`measure-pairs.csv`, `measure-o2-pairs.csv`, `pooled-elapsed.json` and
`pooled-cpu.json`. Queue jobs 273 and 293; commits b3c58ded9e, 94540c1e19,
5736bd5ead.
