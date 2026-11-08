# Redundant stack saves emitted an invalid BPF register

Fixed-size entry allocations can retain stack-save/restore intrinsics after inlining. LLVM's BPF backend emitted R11 moves for those surviving operations even though the BPF ISA has only R0–R10.

## What happened

On 2026-10-04 [9e3eed14](https://github.com/eunomia-bpf/ebpfos/commit/9e3eed14) added post-O2 cleanup of a stack save only when the function had no dynamic alloca and all saved-value users were matching restores. The [whole stack-frame report](https://github.com/eunomia-bpf/ebpfos/blob/9e3eed14/archive/experiments/p-planner/DEAD-STACKFRAMES.md) identifies 12 cut objects rejected with `R11 is invalid`, including `set_pte_range`. The corrected object reached a later denied `folio_add_new_anon_rmap` call in real KVM. Native original/cleaned fixtures matched 100,000 inputs; dynamic allocations and escaped saved values retained their stack operations. Raw: `results/p-asm-lifter-20261004/{r11-diagnostic,dead-stackframes/canonical-cut}/`. All 12 R11 cases advanced to pointer/import failures, with no new admission. The complete cut's 855→857 objects included two unrelated gains; stock admission stayed 140. Nine KVM batches completed. A changed libbpf also moved other first-failure categories, separately from this IR cleanup.

The [recovered October 4 archive](../history/data/p-asm-lifter-20261004.tar.gz.md), published at [60c42d02](https://github.com/eunomia-bpf/ebpfos/commit/60c42d02467cd1b4d175be775dda4a030319a714), now separates the host driver's `guest_load=not_run` row from the manual guest that loaded `cleaned-normalized.o`. The complete [manual guest extract](../history/data/p-asm-lifter-20261004.tar.gz.manual-r11-guest.csv) retains Linux 7.1.8 #1, the denied `folio_add_new_anon_rmap` call, `LOAD_RESULT -13`, case return 1 and `F_GUEST_END`. The later init panic belongs to guest termination, not source-body execution or admission. The [driver-terminal extract](../history/data/p-asm-lifter-20261004.tar.gz.driver-terminals.csv) separately retains the interrupted full stack-frame attempt and its completed nine-batch result, 857 compiled/140 admitted. Joining these different scopes as one driver row would lose the actual refusal or credit an unexecuted body. Preserve the manual object's result alongside the host row at small reporting effort; rerunning would require a distinct matching-object guest result and still could not supply complete closure. This strengthens the existing IR repair's evidence without changing Linux semantics, stock limits or the still-open dynamic-storage obligation, and measures no runtime benefit.

## Root cause

The report identifies leftover intrinsics with no remaining dynamic-frame purpose and backend emission outside the target register set. Inference: ordinary optimization did not eliminate every native stack operation before retargeting.

## Options and trade-offs

Removing all stack intrinsics would be easy and wrong for dynamic or escaping source state. Proving the fixed-frame/matching-use case in LLVM IR removes only redundant operations with small pass effort and preserves the tested behavior. Dynamic source allocation still needs a faithful compiled representation or an honest failure. Deleting R11 instructions afterwards would hide the source/compiler defect from stock analysis. Today's compiler must emit valid BPF before unchanged verification; this repair establishes neither complete Linux closure nor performance or composed execution.

## Decision and rule location

The compiler removed the proven redundant pair before code generation and retained unsupported cases. [Design Compilation](../../docs/design.md) owns faithful LLVM-to-BPF lowering; [AGENTS.md Safety invariant](../../AGENTS.md) excludes verifier weakening and structural bytecode concealment. General dynamic source storage remains open.

## Notice it early

Inspect post-inline/post-O2 IR for stack intrinsics and dynamic allocations, then inspect the emitted registers. Keep dynamic and escaped-save negative cases so a cleanup cannot silently erase source frame behavior.

## Returning-call facts lost between passes, 2026-10-13

The [BusyBox call-transport repair/CSV](../../experiments/p-asm-files/native-stack-facts-20261013.md)
finds four RSP reads and a merged restore surviving in source `do_arch_prctl_64`:
separate source binders proved the returning frames but kept that fact only
in a transient call list. Once other branches lowered, the existing CFG/SSA
proof no longer knew all calls preserved RSP. Persist the proved fact per call
site, with ordinary ABI checks; never infer it for every native function or
remove an observed stack address. The paired same-source compiler check clears
LLVM's named-register backend stop while retaining 20 effect calls and four
stores. One KVM family differential matches 8,192 cases; the actual Linux
caller still rejects its maybe-NULL task-field store and is not executed.
`results/p-native-stack-facts-20261013/` retains before/after IR, checks and logs.
LLVM 18 CallBase string attributes require `Attribute::get`; unlike Function,
its `addFnAttr` has no string overload. The first/final compiler-build logs in
the same run record this API correction without changing the rule's scope.
