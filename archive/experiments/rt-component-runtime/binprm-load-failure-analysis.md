# Rejected replacement loads with complete exec input, 2026-10-14

The exec-limit runtime test now submits a rejected replacement while an old
source call is running and a complete request is waiting. Failure must retain
the current code binding, both owned layouts, registrations, execution holder
and all three scalar input words. A subsequent valid load must acquire one new
handle and continue through the existing migration and publication protocol.

The component is the original Linux `bprm_stack_limits`, selected and measured
in [the first exec component step](binprm-component-analysis.md). This extends
[complete-input conservation](binprm-arrivals-analysis.md). The existing
compiled C loader already changes the descriptor and handle only after a
successful kernel load. No product loader repair was needed. Product code is
still compiled to admitted eBPF through the project's pipeline; C++ prepares
the test objects and uses libbpf's C API, and Python transports and reports.

## Change and failure schedule

`run_time.py --binprm --load-failure` now supports the exec component. The C++
control closes both private entries and accepts a request before loading the
replacement. It reuses the existing rejection test helper; that helper now
reads the base arrival state when the record has three scalar argument words.
The prior two-word wheel interface keeps its layout and behavior.

Eight trials alternate two deliberately invalid unpublished inputs: an unknown
opcode and a read from an uninitialized register. Both use the real kernel
load operation through the compiled C owner. Their errors and raw verifier
diagnostics are retained. Invalid code never becomes a callable version.
The controller compares the complete stable control state, both owned objects
and the whole 56-byte waiting input before and after rejection, and queries
the old program descriptor to check that it remains usable. It restores the
original instruction exactly and retries the same candidate. These are load
failure controls; they do not identify a new compiler failure or admission gain.

The old source call then returns in its original version. Pending input selects
an old registration, blocks migration until explicit pre-execution deferral,
and survives pointer refusal, cancellation and partial publication rollback.
The BTF-generated migration preserves the unchanged 408-byte `linux_binprm`
inside 408/416-byte owned containers. A valid non-null internal pointer refuses
before stores; clearing it permits retry. Successful publication changes both
private entry registrations together. The conserved input selects the new
version, executes once, completes once and is acknowledged once, including
source errors. The inventory contains one private object with no external
aliases; this is not Linux's complete exec object population.

## Evidence and scope

The new raw roots are:

| Raw root under `results/` | Scope |
|---|---|
| `rt-binprm-load-failure-20261014-01/` | Rejected exec replacement loads, separate native/eBPF guests |
| `rt-binprm-load-failure-regression-20261014-01/` | Complete preceding exec-input test, separate native/eBPF guests |
| `rt-binprm-load-failure-wheel-regression-20261014-01/` | Complete preceding wheel recovery test, separate native/eBPF guests |

The retained baselines are `results/rt-binprm-arrivals-20261014-02/` and
`results/rt-wheel-prepared-abort-20261013-01/`. Raw roots retain compressed
commands, source snapshots, selected IR, actual contracts, generated migration,
verifier logs, complete guest output and private `work.tar.gz` archives.
Canonical IR, BTF and images are read in place. No whole-image batch, kernel
change, new native entry, KOperation, verifier rule or budget change is involved.

All six guests pass on their first preparation and execution; control and
BusyBox workload return 0. Each guest has four CPUs and 1 GiB, using the existing
Linux 7.1.8 `#6 SMP PREEMPT` image built with Clang/LLD 18.1.3. Image SHA-256 is
`533673dfcfd09222788d78df9a89c26be907a3f54cdc4035ebb87675d705c784`.
Compiler artifacts are restored from
`results/rt-vm-registered-direct-20261013-02/`. The actual library is
`/var/tmp/sc-native-inline-cr4-20261012/image/tools/bpf/resolve_btfids/libbpf/libbpf.a`,
SHA-256 `7adc6c16ff9fc6ea886bb960bda9d524f23bf2928dac3ca0e19efc84661838d8`.
Actual compiler identities, passes and inputs remain in raw context and the
[context CSV](binprm-load-failure-context.csv).

## Differential result

[`extract_binprm_load_failure.py`](extract_binprm_load_failure.py) passes
78 comparisons. Primary complete native/eBPF streams match, including all
32 load-failure observations. Rejection leaves the candidate empty and the
handle counter unchanged. Restoring the instruction also leaves the stable
owner state unchanged. Valid retry increments the handle counter exactly
once, without changing the old binding, held frame, either object or input.
The invalid-opcode loads return `-EINVAL` with `unknown opcode ff`, processed
0 instructions; uninitialized-register loads return `-EACCES` with
`R9 !read_ok`, processed 1. Both arms retain every actual rejection log.

| Primary measurement, per guest | Result |
|---|---:|
| Rejected loads / valid retries | 8 / 8 |
| Successful loads / closes / publications | 9 / 9 / 9 |
| Original source calls, success / error | 160, 97 / 63 |
| Accepted / deferred / executed / completed / acknowledged inputs | 8 / 8 / 8 / 8 / 8 |
| Accepted inputs returning success / `-E2BIG` | 2 / 6 |
| Held source calls / cancellation cycles / partial publication rollbacks | 8 / 8 / 8 |
| Lifecycle / stale inverse / pointer refusals | 245 / 9 / 8 |
| Unexpected failures | 0 |

All 128 FIFO requests execute once. Primary arrival observations grow from
223 to 231 with eight explicit load-retry records; removing only those new
observations retains every complete preceding arrival row. All other preceding
lifecycle streams remain byte-identical. The original calculation is checked
independently, with 28 negative-count, 21 pointer-space and 14 low-stack-pointer
errors; complete 408-byte records preserve `argmin` on errors. The report also
checks 119 complete owner/migration states, 476 ledger rows and 320 source
entry/return rows. Every three-word input is checked as all 56 bytes.
Per-guest pointer refusals retain both objects byte-for-byte; actual pointer
values remain separate in raw output.

All five primary admitted runtime/source/component executable sections match
the preceding exec-input run. Both regression pairs retain their preceding
complete histories and five executable sections. Primary selected source and
native IR match exactly. Generated migrations and BTF contracts remain
unchanged in all three pairs, and the BusyBox producer remains byte-identical.
Captured primary source snapshots match the final source files. The admitted
manager remains at 14,679 processed instructions; source components remain
1,602/1,599 processed, 163/164 instruction slots and four function records.
All captured verifier limits are 1,000,000. These are measurements of the
recorded L1 image and programs, not admission on an arbitrary upstream kernel.

Nineteen `binprm-load-failure-*.csv` extracts are committed, each at most
818,682 bytes: [comparisons](binprm-load-failure-differential.csv),
[load failures](binprm-load-failure-failures.csv),
[results](binprm-load-failure-results.csv), [arrivals](binprm-load-failure-arrivals.csv),
[source cases](binprm-load-failure-cases.csv),
[owner state](binprm-load-failure-ownership.csv),
[migrations](binprm-load-failure-migrations.csv), [effects](binprm-load-failure-effects.csv),
[entries](binprm-load-failure-entries.csv), [programs](binprm-load-failure-programs.csv),
[verifier](binprm-load-failure-verifier.csv), [timings](binprm-load-failure-timings.csv),
[traces](binprm-load-failure-trace.csv), [context](binprm-load-failure-context.csv),
[migration plan](binprm-load-failure-migration.csv),
[contracts](binprm-load-failure-contracts.csv), [held calls](binprm-load-failure-held.csv),
[pointer preservation](binprm-load-failure-pointers.csv) and
[case coverage](binprm-load-failure-coverage.csv). Primary raw
`extract-command.json.gz`, `extract.log.gz` and `extract_binprm_load_failure.py.gz`
retain the report command, output and code. There is no new preparation failure
or unexpected counterexample to record as a lesson.

## Timing and remaining scope

| Median, microseconds | Separate native guest | Separate eBPF guest |
|---|---:|---:|
| Rejected load | 1,353.524 | 2,298.356 |
| Publication | 1.730 | 10.861 |
| Successful migration copy | 1.466 | 8.156 |
| Layout-epoch closed interval | 574.618 | 984.785 |
| Ordinary fixture call | 0.675 | 1.685 |

Candidate preparation, including rejection, valid loading and typed selection,
has medians 79.237/85.680 ms; retirement is 73.557/102.172 microseconds.
The measured layout-epoch closed interval starts after the held old call,
rejected-load retry and resumed old-source work; it excludes that earlier closed
load period. It includes deliberate migration faults, observations and retries.
Clocks, scheduling and `BPF_PROG_TEST_RUN` transport are included. These timings
are neither isolated source-call costs, total admission downtime nor a speed
ranking. The finite schedule establishes the captured failure behavior, not
general liveness, arbitrary loader failures or physical code reclamation.

The primary BusyBox native-kernel traces observe 1,285/1,405
`bprm_stack_limits` calls. Those counts show real native kernel activity in
the workload; the conserved scalar fixture is measured separately.

The original source still has no switching lookup or counter. Entry-boundary
runtime accounting and test transport cost work. The source calls in this test
are private entries driven by deterministic scalar FIFO requests while BusyBox
runs in the guest. BusyBox's native Linux exec calls are separately traced;
they are not routed through these private entries. RT privately exercises five
BusyBox-path originals with zero live replacements. This step adds no WK
admission credit. The retained stage baseline remains 60/1,012 admitted, target
810 and gap 750. Full exec caller/reference closure, source registrations,
non-null rebasing, executing continuations, prepared-candidate withdrawal,
runtime bootstrap/self-replacement and physical reclamation remain open.

```sh
python3 archive/experiments/rt-component-runtime/run_time.py --binprm --load-failure --wheel-unit results/rt-binprm-component-20261013-01/source-input.bc.gz --out results/rt-binprm-load-failure-new
python3 archive/experiments/rt-component-runtime/run_time.py --binprm --arrivals --wheel-unit results/rt-binprm-component-20261013-01/source-input.bc.gz --out results/rt-binprm-load-failure-regression-new
python3 archive/experiments/rt-component-runtime/run_time.py --wheel --prepared-abort --wheel-unit results/rt-wheel-component-20261013-04/source-input.bc.gz --out results/rt-binprm-load-failure-wheel-regression-new
python3 archive/experiments/rt-component-runtime/extract_binprm_load_failure.py --run results/rt-binprm-load-failure-20261014-01 --regression results/rt-binprm-load-failure-regression-20261014-01 --wheel-regression results/rt-binprm-load-failure-wheel-regression-20261014-01
```
