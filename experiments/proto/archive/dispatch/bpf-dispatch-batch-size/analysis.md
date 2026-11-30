# BPF dispatch hints at three batch lengths

**Question:** Does the Boolean dispatch hint's measured benefit change at
64, 128 and 256 records per entry, with target frequencies, input values and
immediately preceding work fixed? This follows the
[warmup prototype](../bpf-dispatch-warmup/analysis.md).

**Setup:** Six toy entries: eight-case tree, unhinted target-0 guard, and
guard hinting probability 0.890625, each using inline/shared eight-step
recurrences with volatile writes. Counts are masked to 0–127; measured
counts are 0 or 112. Body IR compiles once per style. The new entry bound is
`(records_minus_one & 255) + 1`, so all three lengths use the same six loaded
programs, maps and JIT addresses. Different entries own separate JIT copies.

A 64-record block has 57 selections of target 0 and one per other target;
hot7 swaps 0/7 while preserving counts/seeds. Four seeds each occur 16 times
in the whole block, not equally within each target. Each trial permutes the
block, repeating that exact sequence twice/four times for 128/256 records.
Joint target/count/seed frequencies stay identical across lengths.

101 trials per count use Fisher–Yates, `mt19937_64`,
`uniform_int_distribution` and seed
`0x72616e646f6d0601 + cohort_index*101 + trial`. All 36 variants share the
trial's order and rotate by trial. Every timing follows four **256-record**
replayed warmups (1,024 records at every size), each with a map copy, then a
fifth copy restoring timed length/data. Copies are all 6,168 bytes and
outside timing. Hardware state is not reset.

Clang **18.1.3**, `-O2 -g`, ordinary LLVM 18 BPF v3, entries with
`-fno-jump-tables`; C++/libbpf C API harness and canonical static library.
One **one-CPU, 4-GiB KVM guest** boots the canonical image in place:
**Linux 7.1.8 #10 SMP PREEMPT Tue Oct 6 18:08:32 UTC 2026, x86-64**.
Stock verifier/JIT/budgets are unchanged. Raw `sys_enter` runs the body only
for `getpid`; public program information supplies code/function addresses.

Only BPF is timed. Native C guard/inline separately checks each trial,
distribution and length against an independent C++ single-step oracle.
Hardware task `cpu_cycles` counts user/kernel work, excluding hypervisor;
TSC ticks are separate. A shared unattached-syscall baseline is recorded per
trial. Attachment, copies, native/oracle checks and printing are outside the
window; tracing, entry and counter glue remain. Frequency, physical
affinity, scheduling and host work are uncontrolled; clocksource unobserved.

**Result:** **Six admissions, 7,272 timed BPF batches and 1,212 untimed
native batches**, all matching sums, final observed values and unchanged
inputs/length fields. Extraction checks repeated-block sums modulo 2^64 and
identical final observed fields across lengths. These bounded checks cover
neither every intermediate store nor fault/concurrent/Linux-source semantics.
No native cycles were measured.

All **16** paired changes in per-record hint cost and all eight changes in
target-mismatch cost have middle halves crossing zero. Hint cost is
`(hint_N − guard_N)/N`, computed within trial before comparing lengths.
Example 256−64 changes, median [25th, 75th percentile] cycles/record:

| Count / dominant target | Inline | Shared |
|---|---:|---:|
| 0 / 0 | +1.023 [−8.520, +12.207] | −0.281 [−8.430, +6.117] |
| 0 / 7 | +1.848 [−6.348, +8.027] | −0.527 [−8.598, +7.184] |
| 112 / 0 | +0.012 [−6.816, +5.484] | −3.113 [−7.562, +3.258] |
| 112 / 7 | −1.094 [−14.148, +6.090] | −0.270 [−8.770, +9.086] |

Absolute adjusted cycles/record decrease through their middle half in
**44 of 48** length comparisons. Zero/hot0/inline/hint's 256−64 change is
−20.965 [−29.551, −12.020], versus the relative hint-cost change above.
For raw C and baseline B, `(C_N−B)/N − (C_64−B)/64` retains
`B*(1/64−1/N)`. Baselines cancel inside hint-minus-guard at each length,
and in [batch.csv](batch.csv)'s `(C_N−C_64)/(N−64)`. These comparisons answer
different questions; quartiles are descriptive, not confidence intervals.

All entries have **47 ELF slots/45 instructions, 242 JIT bytes**, nine
conditional branches and eight direct calls. Tree/guard unlinked text and
ten relocations match; hints change ordering, retaining switch weights.
Complete inline programs all have **639 slots/3,786 JIT bytes**, shared
**483 slots/2,749 bytes**. LLVM reports zero-byte BPF stack frames.

| Style | Tree/guard processed | Hint processed | Tree/guard states | Hint states | Tree/guard peak | Hint peak |
|---|---:|---:|---:|---:|---:|---:|
| Inline | 35,511 | 52,084 | 2,197 | 2,247 | 156 | 242 |
| Shared | 32,850 | 49,423 | 2,201 | 2,250 | 157 | 242 |

Budget remains **1,000,000**; maximum states per instruction are 26 versus
31. The preceding constant-bound hint saved 8,491 processed instructions;
this runtime-bound hint adds **16,573**, despite equal JIT widths. This
compares separately compiled source shapes, without isolating a pruning
cause. Runtime lengths need no re-verification after loading the bounded
program. All **168 negative adjusted-cycle samples, 24 negative adjusted
TSC samples** and outliers remain; no sample/baseline multiplexing, filtering
or scaling. Separate windows remain noisy even when baselines cancel.

**What it teaches:** Lower absolute cost per record did not establish a
consistent changed relative hint benefit. A bounded runtime length also
reversed the hint's proof-work advantage. Equal code widths do not predict
verifier work. [Lesson](../../../../../archive/lessons/px2-runtime-bound-reversed-dispatch-proof-work.md).
No invariant-cost proof, general hint policy, isolated branch/entry price,
Linux speed or WK admission gain follows.

**Data/raw:** **19 adjacent CSVs, 576,017 bytes collectively**: raw counters
in [samples.csv](samples.csv), shared [baselines.csv](baselines.csv),
[native-checks.csv](native-checks.csv), [inputs.csv](config.csv),
[permutations.csv](permutations.csv), [results.csv](results.csv),
[dispatch.csv](dispatch.csv), [batch.csv](batch.csv),
[hint-batch.csv](hint-batch.csv), [mismatch.csv](mismatch.csv),
[mismatch-batch.csv](mismatch-batch.csv), [admission.csv](admission.csv),
[functions.csv](functions.csv), [native-functions.csv](native-functions.csv),
[ir.csv](ir.csv), [frontend.csv](frontend.csv), [code.csv](code.csv),
[execution.csv](execution.csv), [shape.csv](shape.csv).
Join samples/baselines by cohort/trial; inputs and base-block permutations
reconstruct every timed/warmup table through repetition.

Raw: [results/proto-bpf-dispatch-batch-size-20261010/](../../../../../results/proto-bpf-dispatch-batch-size-20261010),
**4,532,191 bytes in 127 compressed files**, including seven executed sources,
compiler/IR/objects/loader, full KVM serial/archive, measured/checked fields,
verifier logs, public JIT/native code and saved post-run inspection script.
Archived uncompressed work retires only after analysis/extracts are pushed;
compressed evidence remains. No canonical IR/BTF/image copy, product/kernel
edit or whole-image batch. WK's guest helper carries only this small fixture.

```sh
python3 experiments/proto/archive/dispatch/bpf-dispatch-batch-size/run.py --out results/proto-bpf-dispatch-batch-size-NEW
python3 experiments/proto/archive/dispatch/bpf-dispatch-batch-size/extract.py --out results/proto-bpf-dispatch-batch-size-NEW --csv-dir experiments/proto/archive/dispatch/bpf-dispatch-batch-size
python3 experiments/proto/archive/dispatch/bpf-dispatch-batch-size/inspect.py --out results/proto-bpf-dispatch-batch-size-NEW --csv-dir experiments/proto/archive/dispatch/bpf-dispatch-batch-size
```

**Next:** With the same 1–256 requested length, does a constant-bounded loop
with an early exit change stock proof work versus the runtime countdown?
