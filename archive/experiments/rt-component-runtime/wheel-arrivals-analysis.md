# Timer-wheel input retained through layout migration

The compiled C runtime retains eight actual BusyBox FIFO requests through the
wheel component's layout migration, cancellation, partial publication rollback
and old-code release. Each unstarted request relinquishes its old selection,
selects the new registration, executes the original Linux function once and is
acknowledged once. Separate native/eBPF KVM guests match 160 source calls and all
complete input, control, effect and migration histories. The preceding layout
regression passes unchanged. Four guests pass; all 33 extracted comparisons pass.
Live Linux timer entry routing remains open.

## The input boundary

The [layout step](wheel-layout-analysis.md) already loads and links
`calc_wheel_index`, switches its registered entries while calls are held, and
migrates one owned bucket-expiry/index record between 16 and 24 bytes. This step
keeps both source providers, both component executable sections, BTF contracts
and generated migration unchanged. The original function's source call remains
direct and contains no input queue lookup or per-call switching check.

The unchanged BusyBox shell producer supplies 128 FIFO requests. Each iteration
mounts tmpfs, writes one to seven pages with `dd`, copies and compares its file,
reads the size with `wc`, writes `iteration pages` into the FIFO, waits for its
iteration in `/ack`, then unmounts. As in the preceding step, the controller
maps those scalars to unsigned tick clocks and expiry differences around the
nine wheel levels, overdue/distant cases and unsigned wrap. This is an actual
workload-derived **private** source invocation; it does not intercept BusyBox's
Linux syscalls or replace the host kernel's timer path.

The last FIFO input in each group of sixteen is accepted while both entries
are closed and an old source call is held. Its operation identity, expiry and
clock occupy stable handover storage owned by the existing compiled C runtime.
There are two fixed input records in this fixture; this test uses record/entry
1. The two 64-bit scalar arguments carry no object pointer, old field selector
or callable code reference. Acceptance and registered begin use the same writer
as publication. Begin checks the saved acceptance, chooses the current
registration and reserves pending execution with one claim/ticket. Its selected
target and incarnation return only on success in the invocation's private reply.

The runtime includes the existing `arrival.c`, `registered_arrival.c` and their
writer helpers, together with the compiled loader, reference owner, execution
inventory, registration ledger and migration code. These APIs are connected by
`entry_set_runtime.c`, already used by the time component. The wheel control
header supplies prepared inputs and observes transitions; it implements no
runtime policy. Product C is compiled through the project pipeline into the
admitted manager. C++ uses libbpf's C API for object preparation and finite-test
observations; Python only orchestrates and reports. No native bridge, new
KOperation, kernel primitive, verifier rule/budget, interpreter or code cache is
introduced.

## Conservation and execution

Acceptance preserves the waiting input while duplicate acceptance and closed
begin refuse. After the actual held call returns, a mismatched inverse refuses
removal and the old binding reopens. An actual old source call completes, then
the waiting request obtains an **unstarted** old-code reservation. Closing those
entries does not revoke that reservation: drain, migration and release all
return `EBUSY`. Deferral clears the old claimant and execution/code holder while
retaining the complete operation, acceptance and arguments. The entry owner
relinquishes its selected target. A duplicate deferral refuses before any state
change. The already-closed binding needs no additional close command.

During migration, the same input remains byte-identical and unclaimed through
copy ownership, a failed reacceptance, a complete copy, cancellation, old source
progress after cancellation, another copy, partial registration rollback, fresh
copying, publication and retirement. Inactive destinations are still poisoned
before each copy. Cancellation and rollback preserve the current old source
state and old registrations; retry copies the actual updated value. Reverse
migration still refuses a nonzero reserved prefix before destination stores.
The new type, code and both registrations publish with one migration token.

After the old descriptor is closed, registered begin claims the **same** input
using the new handle and registration incarnation. The relinquished ticket
cannot finish this new claim; a previous acceptance cannot take the current
input. Duplicate begin refuses a claimed record. Marking the actual entry
executing makes deferral return `EBUSY`, retaining input and execution state.
Only then does the original Linux wheel function run, using the saved unsigned
expiry/clock values, and return wholly in the selected version.

Completion marks the input done and clears its actual returned frame together.
Duplicate completion and dispatch of a done input refuse without replaying
source work or changing the completed record. The producer receives its one
acknowledgment only after that completion. Four accepted requests have high-bit
clocks; the full-width values survive unchanged, including wraparound expiry.
[Complete arrivals](wheel-arrivals-arrivals.csv),
[source cases](wheel-arrivals-cases.csv), [entries](wheel-arrivals-entries.csv).

Each handover guest records 9 loads, 9 closes, 9 publications, 160 original
calls, 8 held calls, 237 expected refusals, 8 partial rollbacks, 9 inverse
refusals and zero failures. Its eight accepted inputs are each deferred,
completed, source-executed and acknowledged once. There are 215 arrival
observations, 111 full control/migration states, 444 effect rows and 320 entry/
return observations. Entry 0 executes 64 calls and entry 1 executes 96, with
160 distinct execution tickets. Every FIFO iteration 1–128 appears once.
All nine wheel levels remain exercised.

All 160 source cases match the preceding layout by trial/iteration and every
input/output field. Exactly eight parked FIFO rows execute in the new version,
so only their version markers change. The remaining 152 rows are completely
identical. The old source call after cancellation still updates the value that
the successful retry copies. Final removal clears both registrations and
references while retaining the result of FIFO request 128.
[Owners](wheel-arrivals-ownership.csv), [storage](wheel-arrivals-migrations.csv),
[effects](wheel-arrivals-effects.csv), [verdicts](wheel-arrivals-results.csv).

## KVM and retained evidence

Primary raw is `results/rt-wheel-arrivals-20261013-01`; the preceding layout
regression is `results/rt-wheel-arrivals-regression-20261013-01`. Each runs native
Linux source and compiled eBPF in separate KVM guests on L1 Linux 7.1.8 #6 SMP
PREEMPT, Clang/LLD 18.1.3, four CPUs and 1 GiB. Image
`.build/p-native-source-prototypes-20261013/image/arch/x86/boot/bzImage` has SHA256
`533673dfcfd09222788d78df9a89c26be907a3f54cdc4035ebb87675d705c784`.
The compiler and complete selected lowering stages are restored from
`results/rt-vm-registered-direct-20261013-02`; the small selected wheel input is
reused from `results/rt-wheel-component-20261013-04/source-input.bc.gz`. Native
selection reads the canonical original in place using the existing one-function
extractor. No whole-image preparation/batch or canonical copy runs.

Both first builds and all four first guests pass. Verifier work for the
compiled handover manager is 7,734; component versions are 1,641/1,643, with
206/208 slots and four function records. All limits remain 1,000,000. Each guest
loads nine distinct program IDs referring to the two retained owned maps.
[Context](wheel-arrivals-context.csv), [programs](wheel-arrivals-programs.csv),
[verifier](wheel-arrivals-verifier.csv).

The extractor checks nine complete native/eBPF streams; seven fresh preceding
layout streams against both native/eBPF and the retained baseline; all five
unchanged preceding eBPF executables; four unchanged provider/component
executables; unchanged generated migration and actual BTF contracts; the
unchanged BusyBox producer; and all 160 keyed original source cases. It also
independently checks every conserved input's complete 48 bytes and every old/new
object's complete bytes, claims/holders, publication incarnation, source-call
multiplicity and final removal. The thirteen CSVs are each below 1 MB.
[Differential comparisons](wheel-arrivals-differential.csv).

Final source cleanup removes one empty line at the end of the wheel layout
control header. Original raw source snapshots stay intact. Host-only recompiles
using the exact retained native objects produce **byte-identical complete
controller binaries** for both measured runs, including data and code; these
are the binaries executed by the KVM evidence. Corrected header snapshots,
compile commands, binaries and small rebuild archives remain compressed under
the two raw roots. All other measured source snapshots match the committed
source. This diagnostic performs no additional guest run and changes no product
instruction. Expanded rebuild files are retained until this analysis and CSVs
are pushed; original successful work archives remain compressed.

## Measurements and remaining work

The finite timing windows include test transport, clock and guest scheduling.
Publication ends before timing output. The closed-to-publication interval
includes deliberate failures, input observations, selection and retry copies;
it is not an uninterrupted successful-switch latency. Ordinary compiled call
timing includes `BPF_PROG_TEST_RUN`, excluding surrounding manager entry/return
commands. No speed ranking or isolated ordinary-call overhead follows.
[Raw nanoseconds](wheel-arrivals-timings.csv); medians below are microseconds.

| Operation | Separate native | Compiled eBPF |
|---|---:|---:|
| Prepare and load | 65026.0520 | 54903.7750 |
| Publish | 1.7050 | 7.5300 |
| Successful retry copy | 1.4600 | 6.7650 |
| Canceled copy | 1.5550 | 6.9005 |
| Copy before failed publication | 1.5100 | 6.9400 |
| Closed through failure/retry/publication | 808.2275 | 628.7920 |
| Retire old code | 79.0370 | 88.4020 |
| Ordinary call transport | 0.6750 | 1.6700 |


The BusyBox kernel traces observe 467 native/465 compiled guest calls to the
native host kernel's `calc_wheel_index`; they do not establish routing into the
private replacement. [Trace counts](wheel-arrivals-trace.csv). Privately exercised
BusyBox-path originals remain four, live replaced functions zero, and WK's
60/1,012 (target 810, gap 750) is unchanged by this runtime step.

The complete inventory here is two private registered entries, their one owned
record and the stable scalar input owner. Real Linux timer callers, queues,
embedded aliases, timer/work producer closures, source registration effects,
saved/executing continuations and live BusyBox entry routing remain open.
Executing source work finishes before migration; this step transfers only
unstarted scalar input, not a partial timer operation. Complete bootstrap/runtime
self-replacement closure and physical storage reclamation also remain open.
The finite differential history proves no arbitrary-workload replacement theorem.

```sh
python3 archive/experiments/rt-component-runtime/run_time.py --wheel --arrivals --wheel-unit results/rt-wheel-component-20261013-04/source-input.bc.gz --out results/rt-wheel-arrivals-new
python3 archive/experiments/rt-component-runtime/run_time.py --wheel --layout --wheel-unit results/rt-wheel-component-20261013-04/source-input.bc.gz --out results/rt-wheel-arrivals-regression-new
python3 archive/experiments/rt-component-runtime/extract_wheel_arrivals.py --run results/rt-wheel-arrivals-new --regression results/rt-wheel-arrivals-regression-new
```
