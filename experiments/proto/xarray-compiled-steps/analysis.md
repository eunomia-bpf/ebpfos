# The compiled XArray loop admits when its cursor addresses keep their bounds

Raw: `results/proto-xarray-compiled-steps-20261011/`, including `attempt-1/`,
`attempt-2/` and `attempt-3/`. Six real KVM guests use the canonical stock
image in place: Linux 7.1.8 #10 SMP PREEMPT, four vCPUs, 4 GiB. Three native
userspace guests run 4,320 cases each; three load guests make six loads.
No BPF entry executes. Host builds, LLVM verification, stack/disassembly
counts and object comparisons are compiler diagnostics. `guests.csv` retains
all guest identities and commands' raw paths.

## Selected critical-path question

The [actual-core survey](../core-verifier-loop-cuts/analysis.md) measured
`xas_find_marked` as the largest confirmed CORE body in its selected verifier
clusters: 328 BPF slots. Scalar outlining retained its infinite-loop
rejection. The [native marked-step prototype](../archive/native-abi/xarray-marked-steps/analysis.md)
then showed which traversal state a handwritten step needs; it did not
transform or load the saved LLVM function. This prototype answers that
remaining compiler/admission question for one selected body.

Input is the unchanged selected prepared LLVM module retained at
`results/proto-core-verifier-loop-cuts-20261010/xas_find_marked-original-ir.gz`.
Its first JSON line is a command header, removed before assembly. The inherited
read helpers and source stores remain present. The load driver is the retained
historical driver from `results/proto-bitmap-word-loop-20261011/driver.gz`,
associated with the earlier `181917Z` compiler. This is a frozen-unit experiment,
not a trial of today's WK compiler or a whole-image gain. Clang/LLVM 18 is used;
complete version output, driver bytes and selected IR are compressed in each
attempt. The canonical function and configuration are separately retained
as `canonical-function.c.gz` and `canonical-config.gz` under the raw root.
Canonical IR, BTF and image are never copied.

## Actual transformation and its cost

`shape.cpp` clones the original three-argument pointer-returning function into
`u64 step(cursor, state)`. Maximum and mark are captured in two record cells.
Cross-block SSA definitions, PHIs and newly introduced cross-block PHI loads
are demoted, then represented by full-width record cells. The pass discovers
the original loop through LLVM LoopInfo and cuts its single latch-to-header
edge. Edge stores execute before returning pending. Re-entry dispatches to
the actual saved header; it does not rerun initialization, add a source exit,
cap visits or substitute an independent traversal implementation.

Cells 0/1 hold maximum/mark, 2 holds phase (0 initial, 1 original loop,
2 complete), and 3 holds the returned entry bits. Fifty-two spill cells make
56 cells / **448 bytes**. The original mutable 56-byte `xa_state` remains a
separate bounded cursor argument. Total live cursor plus continuation is
504 bytes; this is not a 504-byte BPF stack frame. NULL cursor/state and unknown
phase return diagnostic status 2; pending returns 0 and completion returns 1.
A completed NULL entry is therefore distinct from pending. The result bits
are not granted typed-pointer rights by integer storage.

Five original constant GEPs name cursor fields. Keeping these pure addresses
out of scalar spill selection and deriving them after the cursor NULL guard
preserves incoming bounds. Three cross-block address spills disappear versus
the naive variant. No mutable tree read is recomputed as a substitute for a
captured source value. Groups of four/sixteen use ordinary compiled calls to
the same step, returning early on completion; their bodies contain no loops.
The load-only entry reports diagnostic step status; the source entry bits
remain in cell 3 and are compared in native execution. It is not a Linux
call replacement. New debug types describe the actual record and original
cursor parameter.
LLVM verifies every emitted module and LoopInfo confirms zero step loops.

`functions.csv`, `layout.csv`, `state.csv` and `btf.csv` retain compiler costs:

| Body | BPF slots | BPF stack bytes | Static memory loads / stores |
|---|---:|---:|---:|
| Original | 328 | 64 | 28 / 24 |
| Naive step with scalar address spills | 500 | 0 | 98 / 105 |
| Step deriving cursor addresses | 487 | 0 | 88 / 102 |
| Four-call group | 19 | 0 | 0 / 0 |
| Sixteen-call group | 79 | 0 | 0 / 0 |

The five inherited memory helpers each occupy two slots. These static counts
include compiler spills and branch alternatives; they are neither dynamic
source event counts nor cycle measurements. The conservative record and
extra memory instructions are a measured cost, not a minimal-liveness result.

## Stock admission

`attempt-2/loads/` retains the original, naive step, correct step and two group
verdicts. `attempt-3/final-loads/2.*.gz` retains a final correct-step reload.
`admission.csv` records all six loads and explored-state statistics:

| Variant | Loaded slots | Processed instructions | Total / peak states | Verdict |
|---|---:|---:|---:|---|
| Original | 348 | 130 | 10 / 10 | infinite loop at instruction 69 |
| Naive step | 526 | 112 | 6 / 6 | scalar address at cursor store |
| Correct step, both loads | 513 | 729 | 42 / 42 | admitted |
| Four-call group | 532 | 748 | 44 / 44 | admitted |
| Sixteen-call group | 592 | 808 | 51 / 51 | admitted |

The original reaches loop detection before either jump-sequence or processed
instruction limits. The corrected step has a larger body yet a finite
verification path. In the failed naive load, the record has 472 bytes:
a reload from `state + 120` produces `scalar()`, followed by a rejected byte
store through that value. Cursor-field offsets alone did not preserve the
pointer capability. Rebuilding the field address from the checked incoming
cursor changes that failure into admission without granting rights to scalar
pointer bits or changing the verifier.

Detailed level-2 logs explicitly validate the named step and five inherited
read helpers independently; the group objects also validate their group.
They have seven/eight global BTF functions including the load entry.
`named-checks.csv` retains each validation start and successful named check.
The original uses compact level-4 statistics. Log storage changes diagnostics
only. The loaders call libbpf's C API against stock BPF_PROG_LOAD with unchanged
budgets. `diagnostics.csv` preserves the load entry's `UNKNOWN` reference-size
message even in admitted objects; a successful named check is not inferred
from the absence of diagnostics. Saved errno 22 in admitted rows is stale;
rc 0 is the recorded successful verdict.

The driver supplies synthetic bounded writable cursor storage. Neither this
contract nor the inherited read-helper contract establishes arbitrary real
kernel node lifetime, cursor field ownership or U's approved typed-store rule.
Those checks still belong to the compiler and U. No runtime or product
transformation is installed, and no WK function is credited as newly admitted.

## Native behavior across actual cuts

`attempt-3/native/0.csv.gz` supplies all final cases; `cases.csv` commits their
small data. Eight private layouts cover empty, marked/unmarked direct head,
single-entry leaf, dense leaf, sparse/boundary two-level trees, and free-slot
tracking. Node/cursor layouts use the saved LLVM DataLayout (56-byte cursor,
576-byte node, slots at 40 and marks at 552). Private objects remain allocated
and unchanged through every call. There are no multi-index sibling entries,
concurrent mutations, dropped RCU scopes, interrupt transitions or kernel
allocation effects in this userspace setup. The earlier native Linux prototype
owns its deeper trees, sibling rewinds and exported-function comparisons.

Each layout crosses marks 0/1/2; starts
0, 1, 7, 31, 63, 64, 65, 127, 4095, 4096; maxima start+65, ULONG_MAX, and
start-1 (zero for start zero); restarted/positioned cursors; and groups 1/4/16.
Positioning follows xas_load's root-range check and ordinary node descent.
All 4,320 results and complete cursor bytes match both the actual saved LLVM
original and a separately written source-style reference for these layouts.
This reference is not an execution of Linux's exported function.

Native-only LLVM hooks observe inherited helper reads plus metadata-marked
source cursor loads/stores. Cursor access addresses are compared by offset
inside the respective cursor copy; tree access addresses and observed values
remain actual bytes/addresses. Generated record traffic is excluded. All
source event arrays match in order, width, address/field and value. Raw and
case column `source_reads` includes these source read **and store** events;
`summary.csv` names the aggregate `source_events` explicitly.

| Group size | Cases | Pending returns | Maximum calls | Fresh-entry errors |
|---|---:|---:|---:|---:|
| 1 | 1,440 | 381 | 5 | 113 |
| 4 | 1,440 | 2 | 2 | 2 |
| 16 | 1,440 | 0 | 1 | 0 |

Each group observes 11,657 source events in total, at most 35 per case.
The final runs have **383 pending returns**. One hundred seventy quantum-1
cases first return pending and ultimately produce a non-NULL entry. Each
group has 33 completed-NULL cases with a real node cursor, confirming that
NULL alone is not a completion protocol. The negative control resets phase
to initial after each pending return while retaining the mutable cursor;
all controls finish, but 115 differ in result or final cursor. The actual
carried SSA state, including `advance`, is necessary.

Every pending return copies the record into a distinct allocation while the
old allocation is still live, then resumes using the new address. All 383
relocations preserve observations. Completion is stable on another call;
invalid phase and NULL inputs return status 2 without observed state change;
record canaries remain intact. A 1,000-call diagnostic watchdog is never reached
and is not inserted into source/BPF code. These finite checks establish the
sampled behavior, not general semantic equivalence, a numeric source loop bound
or safe production re-entry across changes in locks, lifetime or machine context.

## Attempts and retained evidence

Attempt 1 runs all 4,320 cases: results, full cursors and source-reference
comparisons pass, but every trace comparison fails because cursor copies have
different physical addresses. The runner stops before loads. Its source,
failed rc and data remain compressed. Attempt 2 compares cursor field offsets
and includes source stores and free marks for track-free root holes; all 4,320
cases pass and five stock loads complete. Inspection then corrects positioned
cursors outside a root's range rather than treating a masked offset as a valid
position, and fills node counts for the fixture's values. Attempt 3
runs the corrected native matrix; its 4,320 cases pass.

The first extraction incorrectly required all five regenerated BPF objects
to be byte-identical. Four are identical. The correct single-step object's
instruction/function bytes are identical but its `.BTF` section differs;
no explanation of that emitter difference is established here. The failed
extract is retained in `extract-initial.log.gz` and `extract-initial.py.gz`.
`code-comparison.csv` distinguishes whole-object from function-byte equality.
The final object's additional real stock load admits with the same 729
processed instructions and 42 states. No unexecuted metadata equality or
unchanged-verdict assumption replaces that load. `attempts.csv` and both
completion records preserve the original native-only completion and the
additional final load separately.

Fourteen adjacent CSVs total 224,545 bytes, below 1 MB in aggregate; every raw
attempt is cited and its key case/verdict/state data extracted. Compressed raw
retains executed sources, objects/IR, observation data, guest serial streams,
output archives and scratch archives, including failures. Scratch is retired
only after byte comparison against its archive and after analysis/CSVs are
pushed. Compressed raw remains; there is no whole-image batch or timing study.
