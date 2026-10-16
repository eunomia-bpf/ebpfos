# Analysis and compiler handoff to U, V, P and WK

The explicit-check hedge reaches **290/827 known admitted bodies against
151 in the retained proof control**, 139 additional known bodies. This step
adds `update_rq_clock`, with no losses. The remaining split is 345 rejected,
143 unexamined and 49 uncompiled; 778 compile. All 827 before statuses
reproduce. These are independent body verdicts, not one admitted scheduler
object or active replacements. [Counts](counts.csv), [every original](functions.csv).

Raw `results/proto-sched-cpu-offset-checks-20261016-01/` retains the complete
778-unit scan, focused before/after preparations, compressed objects/logs,
four ordinary KVM load groups and a separate timing guest. Seven originals
change, affecting 117 linked roots. Both forms retain the same 15
`__sched_setscheduler` ABI preparation stops; 102 per form receive 204 fresh
load attempts. Of those, 156 reach the verifier and 48 retain earlier libbpf
import failures. Complete diagnostic programs increase 0→1. This is no
whole-image batch. [Scope](scope.csv), [loads](loads.csv), [preparations](preparations.csv).

The proof count retains the preceding matched recipe with NULL/backedge
insertion and prototype bounds omitted. This step combines a checked address
producer with guards; its gain is not attributed to the range branch alone.
The earlier typed entry requirements remain only at their diagnostic roots;
provider checks with other formals do not replace them. The earlier
nonadmitted `switched_to_fair` proof-formal difference remains documented in
that comparison. No causal comparison with WK's newer compiler/image is made.

## Exact source and compiler shape

Earlier fixed-array selection bounds the CPU index but leaves the loaded
`__per_cpu_offset` value unrestricted. Adding that value to a per-CPU
pointer fails ordinary pointer arithmetic. Match an actual simple 64-bit
offset-table load and the original constant section-field address. A PHI or
select matches only if every offset load uses the same CPU value after its
original sign/zero extension. Arbitrary integer offsets, volatile/atomic
offset reads, different CPUs and mismatched extents remain unchanged.

The image BTF supplies the eight-element table and its 64-byte storage.
The source section-root LLVM type is intentionally empty: `%__percpu_layout
= type {}`. Its existing byte-extent description is 159,040, matching the
actual image section. Three initial no-match previews incorrectly demanded a
full structure match or a nonempty LLVM allocation; those diagnostics remain
raw. The final pass checks the existing section description and passes the
actual named per-CPU VAR to helper153. It invents no pointee annotation,
trust, lifetime, nonnull promise or write capability.
[Storage readback](storage-views.csv), [exact sites](sites.csv), [C++ pass](check.cpp).

Immediately before the original integer-to-pointer conversion:

1. Check the original CPU value unsigned against the table extent.
2. Call standard `bpf_per_cpu_ptr` (helper153) on the real section template.
3. Check the returned pointer against NULL, then add the original constant
   field offset and perform the unchanged source operations.

Remove the old address arithmetic and nonvolatile table loads only where
unused. Run the existing check composition afterward. This also removes
unneeded earlier constant table-selection arms. There is no saved state,
resumption or repeated source work. Integer interfaces retain −ERANGE for the
CPU bound and −EFAULT for NULL; other interfaces use the existing diagnostic
terminal operation. Neither error policy proves Linux cleanup/completion or
that the failure cannot occur on a workload. The kernel helper itself checks
`cpu < nr_cpu_ids` and uses Linux `per_cpu_ptr`; its declared result is
nullable and read-only. Those checks and restrictions remain intact.

`update_rq_clock` now completes its own check and its complete diagnostic
program admits, including the real compiled `sched_clock_cpu` provider.
The deadline functions `dl_task_offline_migration` and
`dl_cpuset_cpumask_can_shrink` pass their CPU-offset failure and next reject
`R1 must be referenced or trusted`; neither admits. Other changed bodies
retain earlier CPU-mask, writable-destination or trusted-pointer failures.
[Named evidence](named-checks.csv), [changed bodies](changed-bodies.csv).

All seven roots shrink: `update_rq_clock` 169→75 BPF slots,
`dl_server_apply_params` 627→479, `sched_dl_overflow` 677→534,
`update_group_capacity` 404→287, and smaller reductions in the other three.
The complete root instruction sequences are extracted by symbol length,
including every local block. Code size does not measure latency.
[Sizes](code.csv), [instructions](instructions.csv), [composition movement](rule-composition.csv).
Fourteen writer diagnostics derive two additional rows, for
`select_task_rq_fair` and `update_group_capacity`. Neither is installed;
loading tables stay identical. A field row cannot turn the helper's read-only
result into a writable object. [Exact rows](writer-delta.csv), [summary](writer-summary.csv).

## Per-call check experiment

The separate fragment reads the actual per-CPU `cpu_number` field at byte
81,960. All workers call the same helper and retain its NULL check. A bounded
worker and twin have checked scalar precondition `arg:max:7`; the checked
worker accepts an unrestricted CPU and keeps the range branch. Native
`getcpu` on the pinned CPU supplies the value oracle, not a native timing
baseline or an execution of `update_rq_clock`. Three independently loaded
copies pass nine value checks and six explicit error results. Three
out-of-contract bounded callers refuse `scalar exceeds declared global
maximum 7`. All 33 positive programs have two checked functions.
[Field](cost-field.csv), [checks](cost-checks.csv), [refusals](cost-negative-controls.csv).

The 1,134 timing windows contain 653,184 calls, at 128 or 1,024 calls per
window, with rotating order and three loaded copies. Checked medians are
4.562–6.074 ns/call against bounded 4.258–5.313. Paired checked-minus-bounded
medians range −0.625..+1.504 ns; BPF-identical twin-minus-bounded controls
range −0.625..+1.211 ns. Retain that placement variation: no precise branch
price or speedup follows. The CSVs retain p95/p99 and large outliers; these
are tails of window averages, not individual-call tails. No whole-scheduler
body or native-function latency is assigned. [Windows](cost-samples.csv),
[summary](cost-summary.csv), [paired differences](cost-paired.csv),
[earlier separately scoped check prices](cost-scope.csv).

Loaded worker code grows 10→13 BPF slots, 91→105 JIT bytes and 25→29 x86
instructions. The valid path adds a compare and branch; cold error/return
placement accounts for the other instruction changes. Both workers retain
one helper call, argument setup, the NULL test, constant field address and
the ordinary JIT's checked probe-load sequence. No extra BPF stack spill
appears. Exact JIT bytes include different external call displacements;
proof/twin instruction sequences match after removing only that relocation,
and their loaded BPF bytes match exactly. The JIT is unchanged.
[Complete BPF/JIT instructions](cost-jit-instructions.csv), [code](cost-code.csv),
[comparison](cost-code-identity.csv).

## Limits and handoff

Fifteen final host controls cover exact recipes, same/different CPU merges,
unknown tables/roots, partial extents, volatile/atomic offsets, field bounds,
source load properties and repeat identity. The cost fixture's first C++
build lacked `DebugInfoMetadata.h`; that refusal is retained and corrected
before its first guest. No stale executable supplies evidence.
[Controls](controls.csv), [attempts](attempts.csv).

Use frozen compiler `fab7fa73a013e09e6e5a2b7946fb80e998873686`, LLVM18.1.3/BPFv4,
image SHA256 `4523b5a21be188f8e51102bd6ed6881672ccde8c428040a72018b97042efd21a`,
BTF `30e391a06231dfe5bf6ee46aaaea9f0346027cc45f8e614d5f73120bdc3442bb`.
The image retains approved generic type rules and its historical
2048-function cap; these objects have at most54 functions, below upstream256.
The 156 main instruction-stat records retain limit1,000,000, maximum658,
zero truncated logs. Cost checking retains that limit too. No product,
checker, JIT or budget change, scheduler execution or live switch.
[Verification scope](verification-scope.csv), [cost limits](cost-verifier-limits.csv).

U gets the address recipe and newly visible source-write rows; V gets the
remaining trust and read-only restrictions; P needs no new checker rule or
native producer. WK gets one frozen body witness and one complete diagnostic
program, not a gain for its newer checkpoint. More scalar checks cannot fix
all 143 unexamined interfaces or 49 compilation exclusions. The full827-body
answer and aggregate per-call cost remain incomplete. Canonical inputs and
borrowed builds remain in place; this work creates zero own `.build` trees.


After analysis and CSV push `887501b85`, the completed raw tree was retired
(6,493 files; 1,633,271,808 allocated bytes). Source and extracts remain.
[Removed paths and reader checks](retirement.md).
