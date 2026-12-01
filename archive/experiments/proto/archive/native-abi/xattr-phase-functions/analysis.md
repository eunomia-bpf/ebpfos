# Analysis

Splitting the generated resume dispatcher into three separately verified
phase functions preserves `xattr_resolve_name` on this cohort, but increases
proof work and emitted code. Keep the shared step for this function.

WK STATUS's BusyBox blockers and next layer already have basic cut
measurements. The scoped `181433Z` worklist records this actual BusyBox
function as compiled, own-body rejected, cause `verifier_limit`; the earlier
scoped selection associated it with 209 overlapping BusyBox root closures.
The preceding attribute-lookup prototype already measured its two cuts.
This experiment changes only the boundaries among generated resume entries.
It contributes zero original WK admissions and no product implementation.

`results/proto-xattr-phases-20261014-preflight/` contains the frozen C++
transformation, reader, controller, generic cut dependency and build logs.
All uncut/shared/phase-specific BPF forms and the original native body emit;
no guest runs. Its selected extraction is small and compressed; canonical
IR, BTF and images are reused in place. Executable `.text` and BPF `syscall`
sections match the final run exactly. [Code control](code-control.csv).

`results/proto-xattr-phases-20261014-01/` contains the completed separate
native and compiled four-vCPU KVM boots, image/compiler context, compressed
objects/IR, actual admission logs and raw observations. Linux 7.1.8 #6 uses
Clang/LLD 18.1.3 and the already approved generic verifier extensions, with
analyses and budgets unchanged. BPF target is LLVM 18.1.3/v3. The shared
image differs from WK's scoped image; no pristine-upstream claim is made.
The uncut diagnostic rejects with `infinite loop detected at insn 123`
after 296 processed instructions. Do not relabel WK's complexity failure
as that private-fixture verdict.

The first report wrongly assumes the earlier WK `loop_bound` label and
stops after the actual guest controls pass. The corrected report accepts
either requested failure class, retains the captured `verifier_limit` row,
and reads the same raw outputs. No compiler, object or KVM result changes.
`report-first.log.gz` and the subsequent readbacks retain this correction.
[Attempts](attempts.csv), [priority](priority.csv).

The 302 original native calls agree with their observation clones, expected
handler/error results and complete final source images. The report separately
reconstructs every ordered native read/write and back edge from source
semantics. Both compiled forms agree on all 302 cases each: **604 comparisons,
zero errors**, 100,528 reads and 304 writes in total. Every compiled source
trace prefix and complete source image matches replayed native writes after
each invocation. All 150 error cases per form preserve the caller's name
pointer; valid matches publish exactly one completed suffix pointer.
[Native](native.csv), [comparisons](cases.csv), [coverage](coverage.csv).

Both forms use the same 34-word/272-byte record and two cut edges, detailed
in the README and [saved state](saved-state.csv). Each executes exactly
1,508 table and 20,350 prefix back edges, returning pending 21,858 times,
maximum 2,200 per request. The 44,320 pending/completed raw snapshots include
all 256 backing words and four control words. Every snapshot equals its
counterpart in the other form; the unused tail stays zero and phase/result
fields satisfy the expected return convention. These comparisons cover all
spill bytes but do not independently derive every spill from source semantics.
Done/invalid re-entry preserves the complete fixture. The controller's
65,536-call guard fails on exhaustion; it does not truncate a source loop.
[Records](record-comparisons.csv), [transitions](transitions.csv).

All three phase bodies, their dispatcher and memory helpers have actual
named independent verification. The ordinary functions take a pointer to
the same BTF-described 272-byte scalar record. No new field fact, phase
assumption, runtime source check or verifier-budget change enables them.
The private readers/writers remain the same diagnostic memory contract.
They do not establish live inode/superblock/handler typing or lifetime.

Total processed work **710 → 1,089**, BPF slots **512 → 755**, JIT bytes
**2,615 → 3,941**. The shared source step has 208 slots; the new dispatcher
has 18 and phase bodies 195/139/99. They duplicate forward-reachable suffixes
even though the largest individual body is slightly smaller. No individual
processed-work, isolated load-time or runtime-cycle comparison is measured.
Record size, pending counts and map storage are unchanged. [Measurements](measurements.csv),
[function sizes](function-sizes.csv), [phase entries](phase-functions.csv).

The compiler lesson is to distinguish an entry partition from a disjoint
partition of executable code. Moving every entry into its own function can
repeat the same subsequent work in several verifier bodies. This negative
result leaves selective outlining of another large region unmeasured.
All code remains under this prototype. No new operation, native declaration,
whole-image batch or workstream build tree is created. Temporary work directories
are removed by the runner; compressed evidence and consumed source survive.
