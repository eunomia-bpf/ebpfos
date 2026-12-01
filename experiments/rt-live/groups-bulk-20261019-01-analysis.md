# Distinct copy algorithms on two concurrent credential services

The scoped getgroups follow-up establishes a conflict between two fixed
algorithms and repeated application improvement against separate native Linux.
It **does not pass usefulness experiment 2**: an added uniform adaptive control
wins three of four joint windows. Mutable shared-state acceptance remains open.
New function names linked in place: **0**; all versions replace the same existing
`__x64_sys_getgroups` entry. This is not a whole-image run.

Raw: `results/rt-groups-bulk-20261019-01/`. The declared workload fixes 4,097
shared GIDs, 1,280 inventory requests and 1,024 authorization requests per cost
window, with two cost repetitions. The actual outgoing credential vector is
now transmitted and validated, instead of sending only the earlier service's
checksum. Inventory uses an eight-byte count/serial header, leaving the syscall
destination aligned. Authorization uses a packed one-byte tag, leaving it
unaligned. Replies contain respectively 16,420/16,413 bytes including response
metadata. Both selected servers poison their destination before every syscall;
clients check every ID, count, checksum and membership decision. These are real
co-running local IPC services implemented by the fixture, not third-party
production applications. They share one immutable kernel group_info, not just
equal values. The changed wire workload is not a causal comparison with the
[previous service workload](groups-aggregate-20261019-01-analysis.md).
[Declared inputs](../../archive/experiments/rt-live/groups-bulk-20261019-01-data/workload.csv).

## Implementations and shared framework

`pairs.c` keeps its previously verified conversion-inlined paired stores.
`batched.c` gathers eight converted IDs into a private 32-byte scratch object,
then uses the existing typed `_copy_to_user` boundary. Unaligned outputs use
ordered scalar stores, preserving fault behavior within a GID. Short aligned
copies retry scalar stores in order. A separate helper copies the final zero
to seven IDs. `adaptive.c` uses the same batch structure but paired stores for
unaligned outputs. This obvious alignment-based uniform alternative was
declared before costs, rather than omitted to favor mixed selection. A fourth
resident object is a separately loaded paired copy, not another algorithm.

The earlier batch prototype did not admit. The first two C forms retain real
8193-jump rejections. Moving the scratch object's complete lifetime into a
private helper permits existing returning-loop extraction; an inline tail
then refuses untrusted-pointer arithmetic with unbounded minimum. Moving the
bounded tail into its own helper admits. Final batch/adaptive graphs have
595/673 load instructions and process 6,940/52,396 instructions respectively,
under the unchanged 1,000,000-instruction limit. These are authored algorithm
changes, not bytecode rewriting, loop truncation or verifier changes. All
five source attempts and their actual failures remain in the raw outputs.
[Source attempts](../../archive/experiments/rt-live/groups-bulk-20261019-01-data/source-attempts.csv).

Both source graphs use the common `tools/rt.py source` compile/field-authority/
verify/prepare pipeline. `application_plan.py` only describes commands for the
existing `tools/rt.py run` named link/unlink/rollback service. There is no new
guest runner or function-specific runtime path. Catalog aliases, algorithm
labels and an optional third uniform catalog extend the plan interface;
legacy plans normalize equal and both command files remain byte-identical.
Invalid names and adaptive-name collisions refuse before launch. The strict
reader now checks actual offered versions and unique observation slots for
four resident copies. It also fixes a loop-variable reuse that previously
omitted uniform-policy contrasts for the second client.
[Command](../../archive/experiments/rt-live/shared-groups/README.md), [controls](../../archive/experiments/rt-live/groups-bulk-20261019-01-data/controls.csv).

Execution uses the retained matching **ed435a749** L1 image, configured source
SDK and its existing 34-entry native boundary. Native and compiled workloads
boot separately on that same image. At publication `de2ce1aa0`, the shared
checkout already points to **7bd44b7b** through other workstreams’ work; this run
does not measure that newer image. RT changes no kernel gitlink.
Compilation uses frozen **0d3c5f9ab + NULL64391e131** tools with the source-unit
and import-localization additions from **60dbe85f4**, Clang/LLVM18, and the
real L1 verifier. Tool, source, image, manager and object hashes are extracted;
the source-attempt digest is the selected LLVM unit, while identities.csv
separately records authored C. No native registration, KOperation, verifier
budget/semantics, routing operation or kernel policy was added.
[Executable identities](../../archive/experiments/rt-live/groups-bulk-20261019-01-data/identities.csv).

## Execution and compatibility

The final observed pair and two observer-free cost pairs comprise **six workload
KVM boots, 132,608 checked requests, 2,856 compatibility checks and 84 exact
native/compiled output comparisons**. Every window has positive client overlap.
The observed pair attributes **1,760 actual compiled calls**, with 264 other
warmup-child calls excluded. Both mixed directions observe one nonzero shared
group_info and all four resident version/slot identities execute. The observed
pair is reused for both extracts and is counted only once in these totals.
An earlier two-algorithm observed pair also passes 24 comparisons and is retained
separately; it supplies no observer-free cost credit.
[First extract](../../archive/experiments/rt-live/groups-bulk-20261019-01-data/first/summary.csv),
[repeat](../../archive/experiments/rt-live/groups-bulk-20261019-01-data/repeat/summary.csv),
[calls](../../archive/experiments/rt-live/groups-bulk-20261019-01-data/first/counts.csv),
[objects](../../archive/experiments/rt-live/groups-bulk-20261019-01-data/first/objects.csv),
[overlap](../../archive/experiments/rt-live/groups-bulk-20261019-01-data/repeat/overlap.csv).

The [existing compatibility obligations](../../archive/experiments/rt-live/shared-groups/README.md) remain:
unchanged group/credential representation; no good-version direct kernel-field
write authority; immutable shared storage retained by native credential
references; synchronous helper calls; task leases retained until children drain;
independent peer selection; refused incompatible ngroups store; unchanged
selection/history on refused require-all offers; fully drained rollback journals.
The eight earlier count/size/address/fault cases now include nine additional
byte-prefix faults at 1/2/3/31/32/33/1021/1022/1023 writable bytes. Exact stdout
comparisons include the entire writable-prefix hash, not merely EFAULT or
complete GIDs. All 17 checks pass in every final native/compiled window.
[Checks](../../archive/experiments/rt-live/groups-bulk-20261019-01-data/first/checks.csv),
[offers, refusals and rollback](../../archive/experiments/rt-live/groups-bulk-20261019-01-data/first/commands.csv).
These bounded tests do not prove all mapping races, mutable competing writers,
layout migration, worker/IRQ routing or undo of completed user copies.

## Whole-application costs and counterexample

Costs cover complete request/response IPC, poisoning and validation. Joint
makespans include client fork, logging and drain, from the earlier server batch
start to the later completion. Outer initialization, compatibility checks,
selection commands and metadata export remain outside. The removable observer
is absent from both cost pairs. These are not isolated kernel-call or version-
binding costs, and the step makes no new per-call overhead claim.

Across both cost pairs, uniform bulk inventory request medians are
0.497–0.551 times matched native, versus 0.821–0.905 for paired inventory.
For packed authorization, bulk regresses to 1.132–1.223 times native, while
paired measures 0.827–0.890. Thus the two fixed choices conflict in both
repetitions. Adaptive authorization measures 0.765–0.845 times native.
[First distributions](../../archive/experiments/rt-live/groups-bulk-20261019-01-data/first/distributions.csv),
[repeat distributions](../../archive/experiments/rt-live/groups-bulk-20261019-01-data/repeat/distributions.csv),
[contrasts for both clients](../../archive/experiments/rt-live/groups-bulk-20261019-01-data/repeat/contrasts.csv).

| Cost pair/window | Mixed ms | Matched native ms | Uniform paired ms | Uniform bulk ms | Uniform adaptive ms |
|---|---:|---:|---:|---:|---:|
| First / 03 | 85.157 | 126.816 | 109.319 | 122.988 | 81.957 |
| First / 07 | 81.331 | 122.473 | 104.096 | 110.560 | 75.663 |
| Repeat / 03 | 85.533 | 125.867 | 115.507 | 119.520 | 94.557 |
| Repeat / 07 | 84.347 | 122.401 | 113.524 | 116.960 | 78.772 |

Mixed bulk-inventory/paired-authorization finishes 31.1–33.6% faster than
matched native and 21.9–25.9% faster than uniform paired in all four windows.
It also beats uniform bulk. But its ratios against uniform adaptive are
**1.039, 1.075, 0.905, 1.071**: three losses and one win. Consequently this
experiment supplies no benefit over every uniform alternative. The reverse
assignment, separate paired copy and all native-restored shams remain reported.
Native sham joint ratios range 0.506–1.825 in the first pair and 0.887–0.961
in the repeat, so sequential windows and host variation limit causal claims.
Every maximum and p95/p99 is retained, including mixed request maxima above
1ms in the repeat; no favorable-only repeat or discarded tail is used.
[Joint comparisons](../../archive/experiments/rt-live/groups-bulk-20261019-01-data/joint.csv),
[all first windows](../../archive/experiments/rt-live/groups-bulk-20261019-01-data/first/batch-contrasts.csv),
[all repeat windows](../../archive/experiments/rt-live/groups-bulk-20261019-01-data/repeat/batch-contrasts.csv).

The bounded two-implementation case now has concurrent real IPC, conflicting
fixed policies, repeated measured improvement against native and both fixed
choices, and reported checks. The stronger per-process usefulness criterion
and full mutable PoC6 remain unaccepted. The next policy case must address
this adaptive counterexample rather than reuse the favorable fixed-choice
comparison as acceptance. Entry-refusal work remains the secondary task;
this demonstration makes no headline or refusal-class gain claim.


After analysis/data commit `de2ce1aa0` was pushed, inactive owned service raw
outputs and superseded build work were retired: **5,303 files /
54,231,781 bytes**. This includes the final and earlier service run
outputs whose compact verdicts, counts and complete distributions are already
pushed. The two retained roots remain below3GiB each; active matching images,
SDKs, source/controller tools and prepared candidate objects remain. Current
prepared catalogs, source snapshots and command/publication receipts survive
in the raw root. [Retirement inventory](../../archive/experiments/rt-live/groups-bulk-20261019-01-data/retirement.csv).
