# E2: the private pread chain against matched stock, measured

## Question and the number

The operator's first use case asks for a kernel function specific to a
file and process combination, with a performance improvement. This report
answers with one paired ratio: a compiler-generated private `__x64_sys_pread64`
chain, published for one cgroup over a long-lived descriptor to a hot tmpfs
file, against unmodified stock Linux built from the same configuration.

**It does not beat 1.0.** Specialized over matched stock is 1.0512 in elapsed
time, range [1.0487, 1.1446], stock faster in all five pairs. On process CPU
time it is 1.1333 [1.0667, 1.2000]. The specialized path is, however, faster
than its own generic arm: 0.9532 [0.8791, 1.0383], faster in four of five
pairs. So the constant-field transform removes work relative to the identical
chain without it, and the kernel it runs in costs more than stock by enough to
hide that.

| Comparison, per-boot median then median over five pairs | Ratio | Range | Pairs where the left arm is faster |
|---|---:|---:|---:|
| Specialized / matched stock, elapsed | 1.0512 | [1.0487, 1.1446] | 0/5 |
| Specialized / matched stock, process CPU time | 1.1333 | [1.0667, 1.2000] | 0/5 |
| Generic / matched stock, elapsed | 1.1873 | [1.1023, 1.1932] | 0/5 |
| Specialized / generic, elapsed | 0.9532 | [0.8791, 1.0383] | 4/5 |
| Specialized / generic, process CPU time | 0.9412 | [0.8947, 1.0588] | 4/5 |
| Published specialized / same boot before publication, elapsed | 1.0169 | [0.9321, 1.1485] | 2/5 |
| After restoration / before publication, elapsed | 1.0012 | [0.8839, 1.0194] | 2/5 |

The last two rows are within one boot. Publishing the specialized chain made
no consistent difference to the same workload in the same kernel, and restoring
it changed nothing measurable: the private body and the Native body it replaces
are equally fast here. The between-boot specialized/generic gap of 0.95 is
therefore consistent with the substitution helping, but it is not separable
from boot-to-boot variation on this host.

## Setup and what ran

Fifteen boots in five alternating cycles, order rotated so each cycle starts
with a different arm. Each boot is one arm and runs the unchanged
`low-level file-read` workload three times in each of three stages: before any
publication, under the loader with `--cgroup /sys/fs/cgroup/selected`, and
after restoration. Stock boots run the same nine workload executions with no
loader at all. One workload execution is 1,048,576 `pread(fd, buf, 64, 0)`
calls on one `mkstemp` file in an explicitly mounted tmpfs, each byte-checked
(`checks=1048584` per run).

- Compiled arms: the isolation tree's Native image
  (`inputs/native.bzImage`, built 2026-11-10 03:41) with the arm package
  regenerated from the current `inputs/linked-ir.preopt.bc` in the same job.
- Matched stock: `trees/stock-isolation`, upstream `25c76bea85` exported with
  `git archive`, this configuration, Clang/LLD 18, full LTO, `-Os`. Its
  effective `.config` differs from the tree's only in `CONFIG_PAHOLE_VERSION`
  (131 against 125), `CONFIG_BPF_STACK_SHIFT=13` and the `CONFIG_EBPFOS*`
  family. So the eBPFOS Native build itself is `-Os`, full LTO, and the main
  comparison is like for like.
- Guests: four vCPUs, 2048 MiB, host CPU, `pti=off`, TSC retained and read
  back in every boot, cgroup2 mounted, tmpfs at `/tmp`.

Publication and restoration come from the loader's own receipt for each of the
three repetitions of each compiled boot: `publication_attempted` true,
`published` true, `restored` true, `returncode` 0, tier `trusted`, program ids
8, 18 and 28. All fifteen boots completed with the workload's own exit status
0 in every stage and no kernel fault. The ordinary verifier still rejects this
body (`unreachable insn 73764`, `-EINVAL`), so the tier is recorded as it is:
trusted, not verified.

## Work, as distinct from time

- File-system I/O per run, from `getrusage`: 0 blocks in, 0 blocks out, in all
  135 runs. The workload is tmpfs and the hot path is the page cache, as
  intended; this also confirms the numbers are not a disk measurement.
- Minor faults per run: 32 to 34, identical across arms.
- Retired instructions of the whole QEMU process tree, taken on the host with
  `perf_event_open` (`inherit=1`): stock 13.10e9 [12.84, 13.38], generic
  68.30e9 [67.25, 69.16], specialized 69.29e9 [69.18, 71.35]. Specialized over
  stock is 5.39 [5.17, 5.40]; specialized over generic is 1.014 [1.002, 1.046].
  These are per-boot totals, so they include boot and, in the compiled arms,
  admission and publication work; they bound total work but do not attribute it
  to one operation. Two facts they do support: the two compiled arms differ by
  about 1% in total instructions, and the compiled image's boot costs about
  five times stock's for the same wall time, which is where a support-build
  question belongs rather than in this ratio.

## Limits

- The host is shared. Cycle 0 and cycle 4 carry the two large elapsed ratios
  (1.1446 and 1.1377); cycles 1 to 3 sit at 1.049 to 1.051. The median and the
  full range are both reported, and no pair was dropped.
- Guest hardware counters do not exist here: the isolation kernel prints
  "unsupported CPU family 6 model 183 no PMU driver, software events only", the
  host runs KVM with `enable_pmu=N`, and no `perf(1)` is installed. Counts are
  host-side totals, as described above.
- The stock second line at the upstream default `-O2` needs its own build; it
  is a separate target (`special-measure-o2`) and is not in these five pairs.
- The scope covers `__x64_sys_pread64` for one cgroup. Selection itself is the
  cgroup rule the loader already implements; per-file and per-process selection
  with an unchanged peer is the next measurement, not this one.

## Evidence

Raw: `TREE/raw/specialization/measure/os-20261110/`, with one directory per
boot holding `rows.json`, `instructions.txt`, `launch.sh`, `publication.json`
and the guest's own outputs. `measure.csv` (135 rows), `measure-summary.csv`,
`measure-pairs.csv` and `counters.json` sit beside them. Queue jobs 262
(failed on a call shape), 271 (failed reading the receipt) and 273 (this
cohort); the two failures are retained with their logs.

Run status: measured against matched stock. Hypothesis tested: the private
chain beats stock on this workload. Result: not on this image, by 5%.
