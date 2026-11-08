# Rejected wheel loads preserve old work and BusyBox input

The compiled C loader preserves an active old wheel call and an accepted
BusyBox request when verification refuses its replacement. Restoring the exact
emitted instruction loads the valid candidate, without consuming a handle for
the rejection. The retained request then survives cancellation, partial
publication rollback, layout migration and old-code release, executes once in
the new version and receives one acknowledgement. Separate native/eBPF guests
and the fresh preceding-arrival regression pass. Runtime C and all five admitted
executable sections remain unchanged.

## Component and failure schedule

The component remains Linux's original `calc_wheel_index`, WK `184705Z` row
6291, compiled/admitted/closure-complete and reached five times in the canonical
BusyBox trace. Its [selection](wheel-component-analysis.md),
[layout](wheel-layout-analysis.md) and [input handover](wheel-arrivals-analysis.md)
analyses describe the direct source calls, actual BTF contracts and private
object inventory. Both compiled versions keep the original scalar-pointer
interface and their unchanged source providers. Their entries use actual
16/24-byte owned layouts; generated copies preserve the bucket-expiry/index
pair and the new layout's zero-reserved prefix. The native source is separately
selected from the canonical original, with the existing compiler's C-ABI export
preserving its private fast calling convention. Each component is one BPF object
with four function records. No source timer algorithm is rewritten.

In each of eight trials, an old source call writes its result and remains held
on CPU `trial % 4`. Entries close and the actual sixteenth FIFO request is
accepted into stable compiled handover storage **before** candidate loading.
This moves the loading failure into the closed interval while the old call is
still executing and that unsigned expiry/clock input is waiting. ELF preparation
and loading are still complete before drain or migration begins.

The existing C++ diagnostic in `time_load_failure_control.h` is shared unchanged
with this component. It alters only the first instruction of an unpublished
load input: even trials have an invalid opcode; odd trials read an uninitialized
register. The actual C runtime loader invokes kernel program loading and returns
`EINVAL` or `EACCES`, retaining the real verifier log. The rejected input never
executes. The separate native oracle's C loader invokes the same real kernel
operation for the same candidate metadata; source execution remains native in
that guest. These are diagnostics for failure recovery, not a compiler rewrite
or a way around verifier admission.

Every owner byte before the load description remains equal across rejection
and exact-instruction restoration. This covers handle allocation, program
references, both entry bindings and holders, registration and migration
journals, type selection and the accepted input. Both complete 16/24-byte owned
records also remain equal; the actual old program descriptor still returns
program information. A rejected candidate has no handle or prepared state and
does not advance the next-handle counter. Restoring the emitted instruction
loads the valid candidate once and advances the handle once, while the old
executing holder and accepted input remain intact.

The existing compiled transitions then run unchanged. The old call finishes;
a pending old selection must defer before migration; generated copied
cancellation and failure after the first registration update preserve current
state and input; reverse copying refuses a nonzero reserved prefix before
stores; both entry routes and the new type publish in one epoch. After old code
releases, the retained input selects the new registration, runs the original
wheel function once and completes its real frame and accepted operation together.
Duplicate completion, stale claims and executing deferral continue to refuse
without replay. Source calls cover all nine wheel levels, overdue timers,
distant limits and unsigned clock wrap.

## Executed comparison

Primary raw is `results/rt-wheel-load-failure-20261013-01`; the preceding-arrival
regression is `results/rt-wheel-load-failure-regression-20261013-01`. Each runs
native Linux source and compiled eBPF in separate KVM guests, with four CPUs
and 1 GiB. Both first builds and all four first guests pass. Per primary guest:
8 rejected loads, 9 successful loads/publications/closes, 160 original calls,
8 held calls and 8 accepted/deferred/completed/source-executed/acknowledged FIFO
operations. The 237 preceding lifecycle refusals, 8 partial rollbacks, 9 inverse
refusals and 4 refused reverse migrations remain unchanged. Load rejections are
counted separately. There are 32 complete load-failure observations and 223
arrival observations, including eight explicit valid-load retry observations.
[Rejected loads](wheel-load-failure-failures.csv),
[verdicts](wheel-load-failure-results.csv), [arrivals](wheel-load-failure-arrivals.csv).

L1 is Linux 7.1.8 #6 SMP PREEMPT, Clang/LLD 18.1.3. Image
`.build/p-native-source-prototypes-20261013/image/arch/x86/boot/bzImage` has SHA256
`533673dfcfd09222788d78df9a89c26be907a3f54cdc4035ebb87675d705c784`.
The frozen compiler/stages come from `results/rt-vm-registered-direct-20261013-02`.
The selected 7,072-byte wheel input is reused from
`results/rt-wheel-component-20261013-04/source-input.bc.gz`; native selection
uses the existing one-function extractor on canonical IR in place. No
whole-image preparation/batch or canonical IR/BTF/image copy occurs.
[Context](wheel-load-failure-context.csv), [programs](wheel-load-failure-programs.csv).

The manager and both valid component versions retain their preceding executable
sections: 7,734 and 1,641/1,643 verifier work, respectively, with 206/208 component
slots and four function records. Limits remain 1,000,000. Rejected logs retain
`unknown opcode ff` at zero processed instructions and `R9 !read_ok` at one.
Both arms perform eight actual kernel refusals. No kernel primitive,
KOperation, verifier rule/budget, interpreter, JIT or code cache changes.
Product transitions remain C compiled through the project's own pipeline into
admitted eBPF; C++ uses libbpf's C API for ELF/BTF preparation and diagnostic
observations, and Python orchestrates/extracts. [Verifier](wheel-load-failure-verifier.csv).

The extractor compares eleven complete primary native/eBPF streams, nine
complete fresh preceding streams against their retained baseline, and the
primary lifecycle streams against that baseline. The preceding 215-row input
history remains exact with eight added retry observations. It also checks both
complete owned storage images and every accepted 48-byte input, actual old/new
registration identities, unchanged selected source/native IR, generated
migration, actual BTF contracts, BusyBox producer and all five admitted
executables in both fresh runs. Source snapshots match committed source.
[Comparisons](wheel-load-failure-differential.csv),
[cases](wheel-load-failure-cases.csv), [owners](wheel-load-failure-ownership.csv),
[storage](wheel-load-failure-migrations.csv), [effects](wheel-load-failure-effects.csv),
[entries](wheel-load-failure-entries.csv). Fourteen CSVs are each below 1 MB.
Raw commands, failures, consoles, verifier logs, objects/IR, generated C,
contracts and source snapshots remain compressed; successful work archives
remain under both cited roots.

## Timings and remaining closure

All 52 extracted comparisons pass.

Timings include the finite test transport, clock and guest scheduling. Prepare
now includes the rejected kernel load and restoration/observations; rejected
load has its own window. Publication ends before CSV output. The closed interval
contains deliberate migration/publication failures, observations and retry,
and is not an uninterrupted successful-switch latency. Ordinary compiled calls
include test-run transport, excluding surrounding manager entry/return commands.
No speed ranking or isolated ordinary-call overhead follows.
[Raw nanoseconds](wheel-load-failure-timings.csv); medians below are microseconds.

| Operation | Separate native | Compiled eBPF |
|---|---:|---:|
| Prepare, rejected load and valid retry | 92169.5355 | 111647.4110 |
| Rejected load | 1852.8960 | 2704.3995 |
| Publish | 1.8005 | 7.9200 |
| Successful migration copy | 1.4950 | 6.6150 |
| Closed through migration failure/retry/publication | 816.5930 | 895.8595 |
| Retire old code | 81.9770 | 88.0620 |
| Ordinary call transport | 0.7400 | 1.7600 |


Primary BusyBox traces contain 622 native/560 compiled guest kernel calls.
The traces are native kernel BusyBox activity in each guest and do not establish
routing into the private replacement. [Traces](wheel-load-failure-trace.csv).
Privately exercised BusyBox-path originals remain four, live replaced functions
zero, and the measured WK `184705Z` 60/1,012 (target 810, gap 750) receives no new
admission credit from this runtime step.

The finite inventory remains two private entries, one pointer-free owned record
and stable scalar input. Real timer caller/queue/alias/producer closures, source
registration effects, executing continuations, live BusyBox entry routing,
complete bootstrap/runtime self-replacement and physical storage reclamation
remain open. These finite differential checks do not establish arbitrary-workload
replacement correctness.

```sh
python3 archive/experiments/rt-component-runtime/run_time.py --wheel --load-failure --wheel-unit results/rt-wheel-component-20261013-04/source-input.bc.gz --out results/rt-wheel-load-failure-new
python3 archive/experiments/rt-component-runtime/run_time.py --wheel --arrivals --wheel-unit results/rt-wheel-component-20261013-04/source-input.bc.gz --out results/rt-wheel-load-failure-regression-new
python3 archive/experiments/rt-component-runtime/extract_wheel_load_failure.py --run results/rt-wheel-load-failure-new --regression results/rt-wheel-load-failure-regression-new
```
