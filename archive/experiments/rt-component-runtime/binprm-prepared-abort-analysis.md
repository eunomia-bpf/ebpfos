# Withdraw an admitted exec replacement before publication, 2026-10-14

The exec-limit runtime test now withdraws an admitted replacement while an old
source call is still running and a complete input is waiting. The compiled C
owner closes only the unpublished candidate, reopens the old entries and retains
the input. A fresh candidate then replaces the old version through the existing
quiescence, BTF migration and registration protocol. Delayed withdrawal commands
must leave the fresh code and completed source work intact.

This extends [rejected-load recovery](binprm-load-failure-analysis.md) for the
original Linux `bprm_stack_limits` selected in
[the first exec component step](binprm-component-analysis.md). The existing
compiled C release and reopen operations already express this behavior; this
step extends their execution test. Product loader, entry, migration and ledger
code remain C compiled through the project's pipeline to admitted eBPF. C++
prepares objects and drives the test through libbpf's C API; Python transports
and reports. No new product loader operation was needed.

## Withdrawal schedule

`run_time.py --binprm --prepared-abort` reuses the wheel withdrawal test with
the exec component's three-word input. The shared observation helper now reads
the base arrival claim when the complete record has three argument words;
the existing two-word interface keeps its layout and behavior.

Each trial first closes both private entries, retains the old executing call
and accepts one request. A deliberately rejected load leaves all stable owner
state and input unchanged; valid retry produces an admitted, typed candidate.
An incompatible layout then refuses linking. The compiled owner discards that
candidate while the old source frame remains active. Running the closed
descriptor refuses, as do duplicate closure, closure through the wrong old
handle and reopening a different version.

Reopening the old entries permits the accepted input to select an old
registration without executing source code. Closing again leaves both the
executing frame and pending frame blocking retirement. Explicit pre-execution
deferral returns the input to waiting. Loading a fresh candidate can reuse the
numeric descriptor; the discarded load handle must still refuse to close it.
No old snapshot is restored. The original call then finishes in its old version,
and the request survives the existing cancellation, pointer-refusal, copy and
partial-publication rollback tests before executing once in the published
version. A delayed old reopen is submitted after completion and acknowledgment;
it must retain the new binding, current owned state and completed input.

The BTF-generated migration still preserves the complete unchanged 408-byte
`linux_binprm` inside 408/416-byte outer containers. The private inventory has
one object, no external aliases and two runtime entry registrations. A valid
internal pointer deliberately constructed by the fixture refuses before any
migration store; clearing it permits retry. Non-null rebasing and Linux's full
exec population are outside this inventory.

## Evidence

The new raw roots are:

| Raw root under `results/` | Scope |
|---|---|
| `rt-binprm-prepared-abort-20261014-01/` | Admitted-candidate withdrawal, separate native/eBPF guests |
| `rt-binprm-prepared-abort-regression-20261014-01/` | Complete preceding exec rejected-load test, separate native/eBPF guests |
| `rt-binprm-prepared-abort-wheel-regression-20261014-01/` | Complete preceding wheel recovery test, separate native/eBPF guests |

Retained baselines are `results/rt-binprm-load-failure-20261014-01/` and
`results/rt-wheel-prepared-abort-20261013-01/`. Commands, source snapshots,
selected IR, actual BTF contracts, generated migration, raw verifier failures
and complete guest output are compressed in each new root, with private
derived work retained in `work.tar.gz`. Canonical IR, BTF and images are read
in place. No whole-image batch, kernel change, new native entry, KOperation,
verifier rule or budget change is involved.

All six guests pass on their first preparation and execution; both control
and BusyBox workload return 0. Each uses four CPUs and 1 GiB, the existing
Linux 7.1.8 `#6 SMP PREEMPT` image built with Clang/LLD 18.1.3, SHA-256
`533673dfcfd09222788d78df9a89c26be907a3f54cdc4035ebb87675d705c784`.
Compiler artifacts are restored from
`results/rt-vm-registered-direct-20261013-02/`. The actual libbpf archive is
`/var/tmp/sc-native-inline-cr4-20261012/image/tools/bpf/resolve_btfids/libbpf/libbpf.a`,
SHA-256 `7adc6c16ff9fc6ea886bb960bda9d524f23bf2928dac3ca0e19efc84661838d8`.
Recorded compiler identities, passes and input paths remain in raw context
and the [context CSV](binprm-prepared-abort-context.csv).

## Differential result

[`extract_binprm_prepared_abort.py`](extract_binprm_prepared_abort.py) passes
75 comparisons. It compares complete native/eBPF streams, checks all 88
withdrawal records, and checks the old executing frame, both owned objects
and all 56 input bytes through each withdrawal boundary. It separately verifies
every complete preceding exec-load and wheel recovery history. The primary's
generations and handles change because additional candidates are loaded and
closed; those histories are compared in full to native rather than projected
onto old handle numbers. All complete source cases still match the preceding
exec run exactly.

| Primary measurement, per guest | Result |
|---|---:|
| Successful loads / closes / publications | 17 / 17 / 9 |
| Withdrawn candidates / old-entry reopenings | 8 / 8 |
| Intentionally rejected loads | 8 |
| Descriptor numbers reused for fresh candidates | 8 |
| Original source calls, success / error | 160, 97 / 63 |
| Accepted / deferred / executed / completed / acknowledged inputs | 8 / 16 / 8 / 8 / 8 |
| Accepted inputs returning success / `-E2BIG` | 2 / 6 |
| Held calls / migration cancellations / partial publication rollbacks | 8 / 8 / 8 |
| Lifecycle / stale inverse / pointer refusals | 341 / 9 / 8 |
| Unexpected failures | 0 |

Every numeric candidate descriptor is reused by a different load in both
primary guests, for 16 observed reuses. The old handle refuses with `-ESTALE`
and preserves the complete current control state. Closed-candidate execution
refuses `-EBADF`; duplicate closure and reopening the wrong version also refuse.
The old call remains executing while the input is reserved and deferred.
After publication, retirement, source completion and acknowledgment, a delayed
old reopen refuses while retaining the completed input record and the complete
current source state. Successful reopening does not restore a saved payload
or repeat source work.

Primary histories retain 255 complete arrival observations, 32 rejected-load
observations, 119 owner/migration states, 476 effect rows and 320 source
entry/return rows. All 128 FIFO iterations execute once. Independent source
arithmetic checks cover 28 negative-count, 21 pointer-space and 14 low-stack
pointer errors, retaining `argmin` on error; zero and maximum signed counts
remain covered. Full old/new BTF storage is checked across migration and
rollback. Pointer addresses remain separate in raw observations, with complete
source and inactive bytes unchanged on each refusal.

All five primary admitted runtime/source/component executable sections match
the preceding exec-load run. Both regression pairs retain all five preceding
executable sections. Selected source/native IR, generated migrations, BTF
contracts and BusyBox producer remain unchanged. Captured primary source
snapshots match the final source files. The manager remains at 14,679 processed
instructions; source components remain 1,602/1,599, 163/164 instruction slots
and four function records. Captured limits remain 1,000,000. Raw intentional
rejections retain `unknown opcode ff`/`-EINVAL` with 0 processed instructions
and `R9 !read_ok`/`-EACCES` with 1. These are admissions and failures for the
recorded L1 image and these objects, not an arbitrary upstream kernel.

Twenty-one `binprm-prepared-abort-*.csv` extracts are committed, each at most
818,834 bytes: [comparisons](binprm-prepared-abort-differential.csv),
[withdrawals](binprm-prepared-abort-aborts.csv),
[descriptor reuse](binprm-prepared-abort-reuse.csv),
[load failures](binprm-prepared-abort-failures.csv),
[results](binprm-prepared-abort-results.csv), [arrivals](binprm-prepared-abort-arrivals.csv),
[source cases](binprm-prepared-abort-cases.csv),
[owner state](binprm-prepared-abort-ownership.csv),
[migrations](binprm-prepared-abort-migrations.csv),
[effects](binprm-prepared-abort-effects.csv), [entries](binprm-prepared-abort-entries.csv),
[programs](binprm-prepared-abort-programs.csv), [verifier](binprm-prepared-abort-verifier.csv),
[timings](binprm-prepared-abort-timings.csv), [traces](binprm-prepared-abort-trace.csv),
[context](binprm-prepared-abort-context.csv), [migration plan](binprm-prepared-abort-migration.csv),
[contracts](binprm-prepared-abort-contracts.csv), [held calls](binprm-prepared-abort-held.csv),
[pointer preservation](binprm-prepared-abort-pointers.csv) and
[case coverage](binprm-prepared-abort-coverage.csv). Primary raw
`extract-command.json.gz`, `extract.log.gz` and `extract_binprm_prepared_abort.py.gz`
retain the report command, output and code. The tests extend existing withdrawal
coverage; they found no new unexpected failure requiring a lesson update.

## Timing

| Median, microseconds | Separate native guest | Separate eBPF guest |
|---|---:|---:|
| Candidate withdrawal | 77.696 | 86.076 |
| Old-entry reopening | 1.665 | 8.682 |
| Publication | 1.740 | 7.211 |
| Successful migration copy | 1.535 | 7.637 |
| Layout-epoch closed interval | 250.850 | 417.459 |
| Ordinary fixture call | 0.990 | 1.801 |

Combined candidate preparation medians are 73.037/93.228 ms; they include
the rejected attempt and both successful preparations but exclude the separately
timed withdrawal/reopen operations. Retirement is 10.800/14.535 microseconds.
The layout-epoch closed interval starts after withdrawal, fresh loading and
resumed old-source work, so it is not total admission downtime. It includes
deliberate migration faults, observations and retry. Fixture clocks, scheduling
and `BPF_PROG_TEST_RUN` transport are included; these are not isolated source-call
costs or a speed ranking. Raw timings and each guest's measurements are retained.

The primary BusyBox native-kernel traces observe 1,231/1,385
`bprm_stack_limits` calls. They establish native kernel activity under the
workload; the conserved scalar requests remain a separate private test.

## Remaining scope

The original source has no switching lookup or counter. Entry-boundary runtime
accounting and test transport cost work. These are private entries driven by
deterministic scalar FIFO requests while BusyBox runs in the guest; they do
not route Linux's live exec calls. RT still privately exercises five BusyBox-path
originals, with zero live replacements and no new WK admission credit. The
current retained stage baseline is 60/1,012 admitted, target 810 and gap 750.
Full exec caller/reference closure, source registrations, non-null rebasing,
executing continuations, runtime bootstrap/self-replacement and physical
reclamation remain open. Closing an owned descriptor is not a proof of physical
code reclamation; the finite failure schedule is not general liveness.

```sh
python3 archive/experiments/rt-component-runtime/run_time.py --binprm --prepared-abort --wheel-unit results/rt-binprm-component-20261013-01/source-input.bc.gz --out results/rt-binprm-prepared-abort-new
python3 archive/experiments/rt-component-runtime/run_time.py --binprm --load-failure --wheel-unit results/rt-binprm-component-20261013-01/source-input.bc.gz --out results/rt-binprm-prepared-abort-regression-new
python3 archive/experiments/rt-component-runtime/run_time.py --wheel --prepared-abort --wheel-unit results/rt-wheel-component-20261013-04/source-input.bc.gz --out results/rt-binprm-prepared-abort-wheel-regression-new
python3 archive/experiments/rt-component-runtime/extract_binprm_prepared_abort.py --run results/rt-binprm-prepared-abort-20261014-01 --regression results/rt-binprm-prepared-abort-regression-20261014-01 --wheel-regression results/rt-binprm-prepared-abort-wheel-regression-20261014-01
```
