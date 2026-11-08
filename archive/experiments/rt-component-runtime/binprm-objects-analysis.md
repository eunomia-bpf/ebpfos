# Migrate three live exec records in one epoch, 2026-10-14

The exec component now has a measured three-record mode. All three records
receive calls to the original Linux `bprm_stack_limits`; their layout users
publish together only after all copies finish. Separate native and eBPF KVM
guests agree on complete histories, including cancellation after one copy and
a third-record refusal after two copies. Retry preserves subsequent old-source
work on every record. Six guests pass and 75 report comparisons pass.

This extends [candidate withdrawal](binprm-prepared-abort-analysis.md) on the
[chosen original exec component](binprm-component-analysis.md). It adds state
population coverage, not another Linux function or live Linux exec route.

## Implementation

`run_time.py --binprm --binprm-objects` builds three declared private roots
in each layout's owned map. Every root contains the unchanged 408-byte
`linux_binprm`; the new outer layout adds the same eight-byte zero prefix.
The source entry takes a checked object selector and passes the selected inner
record directly to the unchanged original function. There is no record copy
on a source call. The request's new selector exists only in this mode; the
single-record interface and preceding wheel interface keep their layouts.
The waiting-input test remains bound to root 0 and retains its complete existing
three-word scalar input. Roots 1 and 2 receive independently initialized source
calls before migration, after cancellation and after publication.

The existing compiled C migration cursor already supports an object count.
The exec owner now declares all three roots and rejects a one-root inventory
for this mode. Each copy claims its ordinal through the existing writer and
advances only after the actual BTF-generated copy succeeds. Publication requires
three completed copies. The same generated per-record forward/reverse code
and migration plan remain unchanged. Source/provider code is still selected
from original Linux IR; C runtime and entry code use the project's compiler
pipeline and stock admission on the recorded L1 image. C++ prepares objects
and uses libbpf's C API; Python orchestrates and reports.

After closing and draining the two declared private entry users, cancellation
copies only root 0. Roots 1 and 2 remain poisoned inactive storage. An attempted
publication refuses; abort preserves all active roots and old registrations.
Old source then changes each live record. A new attempt constructs a valid
internal filename pointer in root 2 before starting the epoch. Copies 0 and 1
succeed, copy 2 refuses before its destination stores, and publication refuses
with the cursor at two of three. Abort leaves every old record unchanged.
Clearing the pointer permits a fresh complete copy. A failed second registration
still reverses the first registration, and retry republishes both entry users
and the three-record layout together.

The test also retains the prior reverse-default refusal, root-0 pointer refusal,
held calls, rejected loads, admitted-candidate withdrawal, descriptor reuse,
pending-input deferral and stale-command checks. The population and user
inventory are supplied private fixture roots; this does not discover every
Linux exec object, external alias or task frame.

## Runs and result

| Raw root under `results/` | Scope and outcome |
|---|---|
| `rt-binprm-objects-20261014-01/` | Three-record migration; separate native/eBPF control and BusyBox workload return 0 |
| `rt-binprm-objects-regression-20261014-01/` | Complete preceding single-record exec withdrawal test; both guests return 0 |
| `rt-binprm-objects-wheel-regression-20261014-01/` | Complete preceding wheel recovery test; both guests return 0 |

All six guests pass on the first build and execution. Raw commands, selected
source/native IR, actual contracts, generated copies, source snapshots, complete
guest output and verifier logs are compressed in those roots. Private build
artifacts remain in `work.tar.gz`; canonical IR, BTF and images are read in place.
Baselines are `results/rt-binprm-prepared-abort-20261014-01/` and
`results/rt-wheel-prepared-abort-20261013-01/`.

| Primary result, per guest | Count |
|---|---:|
| Live records | 3 |
| Original calls: root 0 / root 1 / root 2 | 160 / 24 / 24 |
| Total source success / error | 126 / 82 |
| Loads / closes / publications | 17 / 17 / 9 |
| Held calls / withdrawn candidates / rejected loads | 8 / 8 / 8 |
| Accepted / deferred / executed / completed / acknowledged inputs | 8 / 16 / 8 / 8 / 8 |
| Lifecycle / stale inverse / pointer refusals | 373 / 9 / 16 |
| Partial registration rollbacks | 8 |
| Unexpected failures | 0 |

[`extract_binprm_objects.py`](extract_binprm_objects.py) compares the complete
primary streams to native and independently checks each source result and all
408 bytes against that record's own preceding progress. The 82 errors comprise
36 negative-count, 27 pointer-space and 19 low-stack-pointer cases. All 128
FIFO requests execute once. The additional 48 calls are to roots 1 and 2.
Every original root-0 case field matches the preceding single-record run after
separating the new selector column and additional-object rows; this comparison
does not project the new native/eBPF histories.

The report replays all 405 complete object observations against source progress.
It verifies poisoned uncopied destinations after cancellation, preserved current
source state, all three copies at publication, and 48 per-guest partial-pointer
observations with full source preservation and an unchanged refused destination.
Raw numeric pointers remain separate between guests. The entry itself constructs
the valid internal pointer, and reports zero unexpected failures.
There are 135 owner/migration states, 540 ledger rows, 416 source entry/return
rows and 263 full input observations. All sixteen descriptor reuses across
the primary guests still refuse stale handles. Delayed reopening after source
completion retains the completed root-0 input and current state.

Both complete preceding regressions retain their full histories and all five
admitted executable sections. The primary retains both original Linux provider
executables and exact selected source/native IR. Entry and owner executables
change to select roots and account for three copies; their actual admissions
are measured. The manager reports 14,725 processed instructions, components
4,696/4,708, with 168/171 instruction slots and four function records. These
counts include the new reachable object contexts. All captured verifier limits
remain 1,000,000. The generated per-record C and migration plan match the
preceding run exactly; actual new contracts retain matching old/new entry
prototypes and the corresponding BTF storage versions. Captured primary
sources match the final source files.

The initial extraction retained a single-record expectation for the publication
copy count and stopped with an assertion at expected 1 versus actual 3. The
report now checks 3 at publication and 1 after partial cancellation. No guest
or product behavior changed for this report correction; the observed diagnostic
is recorded in primary raw `extract-initial-diagnostic.json.gz`.

Twenty-four adjacent `binprm-objects-*.csv` extracts, each at most 929,171 bytes,
retain [comparisons](binprm-objects-differential.csv),
[source cases](binprm-objects-cases.csv), [results](binprm-objects-results.csv),
[current objects](binprm-objects-objects.csv),
[both layout stores](binprm-objects-object_storage.csv),
[partial-pointer preservation](binprm-objects-partial_pointers.csv),
[migrations](binprm-objects-migrations.csv), [owner state](binprm-objects-ownership.csv),
[effects](binprm-objects-effects.csv), [entries](binprm-objects-entries.csv),
[arrivals](binprm-objects-arrivals.csv), [withdrawals](binprm-objects-aborts.csv),
[reuse](binprm-objects-reuse.csv), [load failures](binprm-objects-failures.csv),
[programs](binprm-objects-programs.csv), [verifier](binprm-objects-verifier.csv),
[timings](binprm-objects-timings.csv), [context](binprm-objects-context.csv),
[traces](binprm-objects-trace.csv), [contracts](binprm-objects-contracts.csv),
[migration plan](binprm-objects-migration.csv), [held calls](binprm-objects-held.csv),
[root-0 pointer preservation](binprm-objects-pointers.csv) and
[coverage](binprm-objects-coverage.csv). Complete raw object histories compare
before extracting current state and both stores into separate size-bounded tables.
Primary raw also retains the report command, code and final output.

## Environment, timing and limits

The four-CPU, 1-GiB guests use Linux 7.1.8 `#6 SMP PREEMPT`, Clang/LLD 18.1.3,
image SHA-256 `533673dfcfd09222788d78df9a89c26be907a3f54cdc4035ebb87675d705c784`.
Compiler artifacts are restored from `results/rt-vm-registered-direct-20261013-02/`.
The existing image-build libbpf archive's resolved path/hash, actual compiler
identities and passes remain in context. No kernel change, new native entry,
KOperation, verifier rule, budget change or whole-image batch is involved.

| Median, microseconds | Separate native guest | Separate eBPF guest |
|---|---:|---:|
| All three successful copies | 4.855 | 44.075 |
| Publication | 1.805 | 22.580 |
| Layout-epoch closed interval | 2,073.946 | 2,303.999 |
| Ordinary root-0 fixture call | 1.030 | 3.730 |

Combined candidate preparation is 383.312/306.590 ms, including rejection and
both successful preparations. The layout interval excludes earlier candidate
withdrawal/loading and resumed source work; it includes the deliberate partial
copy failure, observations and retries. Timings include clocks, scheduling and
`BPF_PROG_TEST_RUN` transport. They are not isolated source costs, total admission
downtime or a causal speed comparison with the earlier one-record experiment.
The original function has unchanged directly bound calls and no switching lookup
or counter; fixture root selection happens at its entry boundary.

BusyBox's native kernel trace observes 2,171/2,087 `bprm_stack_limits` calls in
the primary guests. The scalar fixture remains separate from that native route.
RT still privately exercises five originals and replaces zero live Linux entries.
The October 14 [open native boundary](../../docs/native-set.md) is read and no
entry is added by RT. WK's recorded closure baseline remains 60/1,012; the new
executed-function metric under that boundary belongs to WK's scoped measurement.
This step supplies no additional function admission or percentage claim.
Full caller/object/reference discovery, non-null rebasing, source registrations,
executing continuations, runtime bootstrap/self-replacement and physical
reclamation remain open. This finite private inventory is not general preservation
or liveness for Linux's complete population.

```sh
python3 archive/experiments/rt-component-runtime/run_time.py --binprm --binprm-objects --wheel-unit results/rt-binprm-component-20261013-01/source-input.bc.gz --out results/rt-binprm-objects-new
python3 archive/experiments/rt-component-runtime/run_time.py --binprm --prepared-abort --wheel-unit results/rt-binprm-component-20261013-01/source-input.bc.gz --out results/rt-binprm-objects-regression-new
python3 archive/experiments/rt-component-runtime/run_time.py --wheel --prepared-abort --wheel-unit results/rt-wheel-component-20261013-04/source-input.bc.gz --out results/rt-binprm-objects-wheel-regression-new
python3 archive/experiments/rt-component-runtime/extract_binprm_objects.py --run results/rt-binprm-objects-20261014-01 --regression results/rt-binprm-objects-regression-20261014-01 --wheel-regression results/rt-binprm-objects-wheel-regression-20261014-01
```
