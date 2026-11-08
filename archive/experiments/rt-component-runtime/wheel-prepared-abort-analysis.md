# Withdraw an admitted wheel candidate while old work is active

The compiled runtime withdraws a verified wheel candidate before publication,
retaining the old running call, old registrations, complete owned objects and
accepted BusyBox input. The old entry reopens and that input reserves old code,
then defers before source execution. A fresh candidate loads and publishes; the
same input executes once in the new version. Discarded handles cannot release
a fresh program, including all sixteen observed descriptor-number reuses.
Four separate native/eBPF KVM guests pass all 49 comparisons. The original
160 source calls and all five admitted executables remain unchanged.

## Component and compiled transitions

The component remains `calc_wheel_index`, WK `184705Z` row 6291, admitted and
closure-complete, with five original calls in the canonical BusyBox trace.
Its [selection](wheel-component-analysis.md), [layout](wheel-layout-analysis.md),
[input handover](wheel-arrivals-analysis.md) and
[rejected loading](wheel-load-failure-analysis.md) record the direct source calls,
actual BTF contracts, owned 16/24-byte records and remaining real-Linux closure.
Each version is one BPF object with the original implementation, its existing
compiler-generated C export, the component entry and diagnostic hold callback.
The original scalar-pointer interface and both source providers stay unchanged.
The entries access actual layouts; generated forward/reverse copies preserve
the bucket-expiry/index pair and the new zero-reserved prefix.

Product policy stays in the existing C runtime, compiled through the project
pipeline into admitted eBPF. Its program-reference owner distinguishes an
unpublished prepared program from published code and checks the caller's retained
handle before release. Prepared release can close that candidate while a
different old code handle is executing; published retirement still requires
its holders to drain. Entry reopening checks the expected current binding.
These are already implemented transitions, now exercised on the wheel.

C++ uses libbpf's C API for ELF/BTF preparation, finite diagnostic commands and
observations. The shared `time_prepared_abort_control.h` now takes a request-type
parameter for the closed-descriptor execution test: the wheel supplies its
actual 48-byte request, and the existing time request remains the default.
No other shared diagnostic behavior changes. Python orchestrates and extracts.
No new kernel primitive, KOperation, verifier rule/budget, interpreter, JIT,
code cache or native bridge is added.

## Withdrawal, reopening and fresh loading

Each trial holds an old source call after its original Linux writes, on CPU
`trial % 4`. Both entries close and the sixteenth actual BusyBox FIFO request
is accepted into stable scalar handover storage. The preceding rejected-load
check still runs: invalid input refuses without consuming a handle, and the
exact emitted instruction is restored for a valid candidate load.

Before drain or migration, an incompatible candidate type version refuses
linking and a wrong expected binding refuses reopening. The valid but
unpublished candidate then closes while the old execution record stays intact.
The old registration cells, complete old program reference, old execution slot
and both owned objects remain equal through this withdrawal. Execution through
its closed descriptor returns `EBADF`. Releasing its discarded handle again,
or using that handle to release old code, returns `ESTALE`.

The runtime reopens the expected old entries with the original call still
active; duplicate reopen refuses. The waiting input obtains an unstarted
reservation for that old registration. Closing entries again leaves **two**
old-code holders: the original executing call and the pending input. Both drain
and old-code release refuse. Deferral clears only the unstarted reservation,
retaining the same operation, acceptance and unsigned expiry/clock values;
repeated deferral refuses. No source effect is replayed or pre-abort state
restored. The old descriptor remains valid throughout.

A fresh candidate loads without a second injected load error. Its handle is
new even when its actual descriptor number is reused. A delayed release using
the discarded handle returns `ESTALE` and preserves every complete owner-prefix
byte. After the original call returns, the existing cancellation, state update,
partial registration rollback and retry migration run normally. Both entry
routes, layout and new code publish in one epoch. A delayed reopen naming the
old binding refuses after publication, preserving the current binding, input,
registrations and both complete objects. Old code releases only after drain.
The same accepted input then selects the new registration, runs the original
source once, completes its frame and operation together and is acknowledged.
[Abort histories](wheel-prepared-abort-aborts.csv),
[descriptor reuse](wheel-prepared-abort-reuse.csv),
[accepted input](wheel-prepared-abort-arrivals.csv).

Per primary guest: 17 loads/closes, 9 publications, 160 original source calls,
8 held calls, 8 candidate withdrawals/reopens, 333 expected lifecycle refusals,
8 partial rollbacks, 9 inverse refusals and zero failures. Eight actual kernel
load rejections are counted separately. The eight accepted inputs each have
**two** unstarted deferrals, then one source execution, completion and
acknowledgement. There are 88 complete abort observations, 32 rejected-load
observations and 247 arrival observations; the usual 111 owner/migration states,
444 effect rows and 320 source-entry/return records remain. All nine wheel levels,
overdue/distant cases and unsigned clock wrap still execute.

All 160 source inputs/results/version markers match the preceding rejected-load
run byte for byte. Additional loads consume monotonically increasing handles;
published handles are 3,5,…,17, while discarded candidates are 2,4,…,16.
All sixteen fresh loads across both primary guests reuse their discarded
candidate's descriptor number, with distinct program IDs. Stale release refuses
in every case. This observes descriptor ownership and active-call preservation;
it does not observe physical code-page reclamation.
[Source cases](wheel-prepared-abort-cases.csv), [verdicts](wheel-prepared-abort-results.csv),
[programs](wheel-prepared-abort-programs.csv).

## Executed evidence and regression

Primary raw is `results/rt-wheel-prepared-abort-20261013-01`; the fresh preceding
rejected-load regression is `results/rt-wheel-prepared-abort-regression-20261013-01`.
Both first builds and all four first guests pass. Each native Linux source and
compiled eBPF arm runs in a separate four-CPU, 1-GiB KVM guest on L1 Linux
7.1.8 #6 SMP PREEMPT, Clang/LLD 18.1.3. Image
`.build/p-native-source-prototypes-20261013/image/arch/x86/boot/bzImage` has SHA256
`533673dfcfd09222788d78df9a89c26be907a3f54cdc4035ebb87675d705c784`.
The compiler and all selected stages are restored from
`results/rt-vm-registered-direct-20261013-02`; the 7,072-byte selected wheel input
is reused from `results/rt-wheel-component-20261013-04/source-input.bc.gz`.
The native original is selected alone from canonical IR using the existing
extractor. No whole-image preparation/batch or canonical IR/BTF/image copy runs.
[Context](wheel-prepared-abort-context.csv).

All five admitted executable sections in both fresh runs match the preceding
rejected-load baseline. Manager verifier work stays 7,734, and component work
1,641/1,643, with 206/208 slots and four function records. All limits remain
1,000,000. The real rejected-load logs retain `unknown opcode ff` and `R9 !read_ok`
at zero/one processed instructions. The primary guests each have seventeen
distinct successfully loaded program IDs; the regression guests have nine.
All use the two retained owned maps. [Verifier](wheel-prepared-abort-verifier.csv),
[rejected loads](wheel-prepared-abort-failures.csv).

The extractor checks thirteen complete primary native/eBPF streams; eleven
complete fresh regression streams against native/eBPF and the retained
baseline; unchanged source cases, executable sections, exact selected
source/native IR, generated migration, actual BTF contracts and BusyBox producer.
It independently checks each complete 48-byte input and 16/24-byte storage
image, abort/reopen holders, actual registration incarnation, publication
rollback, migration of current post-cancellation state, execution multiplicity
and final removal. All 49 comparisons pass; sixteen CSVs are each below 1 MB.
[Comparisons](wheel-prepared-abort-differential.csv),
[owners](wheel-prepared-abort-ownership.csv), [storage](wheel-prepared-abort-migrations.csv),
[effects](wheel-prepared-abort-effects.csv), [entries](wheel-prepared-abort-entries.csv).
Measured source snapshots match committed C/C++. Source, commands, consoles,
raw failures, objects/IR, generated C, contracts, verifier logs and successful
work archives remain compressed under both cited roots. No failed build or
guest is omitted.

## Timings and remaining closure

The finite windows include test transport, clock and guest scheduling. Prepare
sums the two candidate preparation/load windows; discard and reopen have
separate windows. Publication ends before CSV output. Closed-to-publication
covers the final close after canceled migration, partial publication failure,
observations and retry copying, excluding the earlier prepared-candidate abort.
It is not an uninterrupted successful-switch latency. Ordinary compiled calls
include test-run transport, excluding surrounding entry/return commands. These
measurements establish no native/eBPF ranking, isolated call cost or cause for
spread between runs. [Raw nanoseconds](wheel-prepared-abort-timings.csv);
medians below are microseconds.

| Operation | Separate native | Compiled eBPF |
|---|---:|---:|
| Two candidate prepare/load windows | 245329.6570 | 109603.6140 |
| Withdraw prepared candidate | 132.6200 | 99.6060 |
| Reopen old entries | 25.1950 | 22.2250 |
| Publish | 23.1850 | 31.6550 |
| Successful migration copy | 24.0450 | 31.9900 |
| Final close through failure/retry/publication | 1211.1220 | 834.4090 |
| Retire old code | 100.8650 | 43.6950 |
| Rejected load | 3041.7805 | 1191.1330 |
| Ordinary call transport | 23.0350 | 19.3650 |


Native-host BusyBox traces contain 795 native/625 compiled guest calls to
`calc_wheel_index`; these are host-kernel activity, not entry routing into the
private replacement. [Traces](wheel-prepared-abort-trace.csv). Privately exercised
BusyBox-path originals remain four and live replaced functions zero. Measured
WK `184705Z` 60/1,012 (target 810, gap 750) gets no admission credit from this
runtime check.

The private inventory is still two entries, one owned record and stable
scalar input. Real timer caller/queue/alias/producer and source registration
closures, executing continuations, live BusyBox routes, complete bootstrap/
runtime self-replacement and physical storage reclamation remain open.
The finite histories do not establish arbitrary-workload replacement correctness.

```sh
python3 archive/experiments/rt-component-runtime/run_time.py --wheel --prepared-abort --wheel-unit results/rt-wheel-component-20261013-04/source-input.bc.gz --out results/rt-wheel-prepared-abort-new
python3 archive/experiments/rt-component-runtime/run_time.py --wheel --load-failure --wheel-unit results/rt-wheel-component-20261013-04/source-input.bc.gz --out results/rt-wheel-prepared-abort-regression-new
python3 archive/experiments/rt-component-runtime/extract_wheel_prepared_abort.py --run results/rt-wheel-prepared-abort-new --regression results/rt-wheel-prepared-abort-regression-new
```
