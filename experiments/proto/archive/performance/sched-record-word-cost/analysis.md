# Analysis and handoff to U, V, P and WK

The explicit-check hedge remains **286 known admitted bodies of827**, compared
with150 in the matched reference without inserted NULL/backedge passes or
prototype bounds rules. The existing [827-row table](../../../../../archive/experiments/proto/archive/typed-memory/sched-record-word-checks/functions.csv)
retains337 refusals,155 unexamined bodies and49 compiler failures. It is a
partial admission count, not proof that every remaining function is inadmissible.
This step prices the last added record-field rule; it changes no census row.
[Counts](counts.csv), [earlier cost scopes](prior-check-costs.csv).

Raw: `results/proto-sched-record-word-cost-20261016-01/`. Frozen WK062409Z /
compiler `fab7fa73a013e09e6e5a2b7946fb80e998873686`, LLVM18.1.3/BPFv4,
image SHA256 `4523b5a21be188f8e51102bd6ed6881672ccde8c428040a72018b97042efd21a`,
image BTF `30e391a06231dfe5bf6ee46aaaea9f0346027cc45f8e614d5f73120bdc3442bb`.
`identity.json.gz` retains source hashes and the census identity under `frozen`;
the actual cost guest uses four CPUs/2GiB, TSC forced and read back twice,
CPU0 affinity and BPF statistics disabled. The frozen census's nested4GiB
setting is not this cost guest's setting. Canonical inputs/images and the
borrowed SDK remain in place; no own `.build` tree.

`source.bc.gz` is small final source unit4014, read from the retained WK zip.
[fixture.cpp](fixture.cpp) selects its unique variable-index volatile i64 load
from argument0 in `find_lock_lowest_rq`. It derives the containing task type
(BTF68271), offset808, width8 and alignment1. It clones that load and its
adjacent empty side-effect compiler barrier into three diagnostic functions,
with the same source debug layout, preserving volatility/alignment. No source
callee or source global is linked. This deliberately excludes the rest of
`find_lock_lowest_rq`: it is not a full-body differential or timing result.
[Extracted source shape](source.csv).

The [generic record pass](../../typed-memory/sched-record-word-checks/check.cpp) sees the same
actual task layout and embedded word (field BTF49993). Run it on all three
workers, then restore the two reference bodies. At the original memory use,
check the original64-bit logical word index against zero. Invalid input
returns integer−34 before a dereference; valid input uses constant-zero GEP
and the original load. No saved state, replay or resume step. The proof
reference and its twin retain variable address arithmetic and `arg:max:0`.
Both forms use `arg:trusted` on the task argument. These are caller contracts
checked by the ordinary function checker; they are not inferred from a type
name. The helper158 producer supplies the actual current task before timing.

All36 positive program loads report exactly two functions and nonzero
verification work, maximum8246 verified instructions. Every program and worker
receives ordinary verification. Retained final log records keep limit1,000,000,
no truncation. The unchanged image has approved typed-store/global-argument
rules and the historical2048-function cap; two-function objects use no larger
cap. [Loads](loads.csv), [retained limits](verifier-limits.csv).
The invalid proof caller with index1 rejects at the declared zero maximum;
the NULL task caller rejects at its typed pointer contract. Each refusal
repeats in all three copies. [Exact messages](negative-controls.csv).

Three valid entries per copy read mask1, matching the pinned controller's
native `sched_getaffinity` result. Three error entries per copy use index1,
UINT64_MAX and2^61; all return−34. The last catches checking a scaled address
instead of the original logical index. All18 controls pass. Each timed root
gets its expected value before timing, loops without unrolling, and validates
both expected==1 and sum==expected*count before returning elapsed time.
No result map, mutation, native function call or instrumentation lies inside
the worker. Two time-helper calls surround the loop; helper158 is outside.
[Result controls](checks.csv), [all windows](samples.csv).

Across three copies,63 rotated rounds and two window sizes,653184 timed calls
produce1134 windows. Checked-minus-proof paired median per-call differences
are−0.302734375 to+0.625ns; checked-minus-twin−0.302734375 to+0.3125ns.
The byte-identical proof/twin worker control itself spans−0.302734375 to
+0.3125ns. For1024-call windows, checked-minus-proof is0,+0.302734375,
−0.302734375ns across copies; twin-minus-proof is+0.302734375,+0.302734375,
−0.302734375ns. Do not turn the first short-window+0.625ns into a universal
check price or subtract the twin as an exact correction. Placement and loop
context remain confounded. [Per-copy medians/p95/p99/max](summary.csv),
[paired differences with tails](paired.csv). All tails describe window
averages, and interruptions/outliers are retained.

The actual loaded worker code is25→27 BPF slots,136→126 JIT bytes and32→35
static x86 instructions. Proof and twin bytes match in both timer forms;
checked bytes match between timer forms. The reference scales index by8 and
adds it to the task pointer. Checked code tests the index and branches; its
constant808-byte field-base add allows compact offsets0..7. Its cold edge
moves−34 and returns. A successful checked return also jumps to the common
epilogue. Both workers retain eight zero-extending byte loads plus fourteen
shift/or instructions: the original load is alignment1. Both have the same
six entry instructions (IBT/nops/frame setup), no worker calls, no stack spill
stores and no extra global loads. At BPF level, both valid paths execute25
slots: the check/constant-address pair replaces the scale/add pair; only two
cold failure slots are added. The same32-slot timer caller retains one
expected-value call and one loop call, with identical stack-store counts.
[Every x86 instruction](native-instructions.csv), [every BPF instruction](bpf-instructions.csv),
[code counts and worker hashes](code.csv).

For U/P: preserve known alignment when it is justified by the actual producer
and source semantics. These byte loads dominate instruction count here; this
experiment does not promote alignment1 or claim eight volatile byte accesses
can always become one. P/V should keep checked caller contracts and verify
that function/type information survives lowering. WK gets the current286/827
partial census and a separately scoped price for its new record guard. No
changes enter product code. No whole scheduler body, BusyBox switch, native
body timing or semantic-completion claim follows from this load fragment.

`attempts/` retains one failed host preparation (new debug subprogram lacked
its compile unit) and three pre-timing KVM failures. Initially LLVM IR
verified but binary BTF had unnamed function arguments; libbpf treated BTF as
optional and attempted loading without it. The two-function information
check stopped before execution. Direct BTF validation then retained the
actual `Invalid arg#1` error. Merely creating parameter debug variables and
then inserting debug-value instructions did not populate the rebuilt scope's
retained-node list. Explicitly retaining those variables after finalization
preserved names and declaration tags; the final ordinary load succeeded.
The direct BTF diagnostic and function-count check protect this observed loss
of independent contracts. No missing-BTF load is counted as a successful
experiment. The report's initial expected refusal wording also differed from
the actual kernel message; it was corrected to retain that exact diagnostic.
[Failed-attempt extract](attempts.csv), [existing debug lesson](../../../../../archive/lessons/debug-type-recovery.md).


After analysis and CSV push `34a8b745c`, the completed raw tree was retired
(1,170 files; 88,043,520 allocated bytes). Source and extracts remain.
[Removed paths and reader checks](retirement.md).
