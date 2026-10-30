# Retain unmodeled source atomic effects

Question: can an omitted Clang atomic expression leave source IRQ/value facts falsely intact or make memory-user information appear complete?

Yes. The valid baseline in `before-valid.log` fails at `atomic_store_restore`: a private saved-flags local is initialized from the existing MC-proved flags snapshot, IRQs are disabled, an atomic store writes zero into the local, and the subsequent restore tests that local. The old producer omits the atomic expression and emits metadata saying an enabled entry returns enabled. The actual C zero store leaves the restore condition false. `before-checker.log` confirms that the unchanged host checker accepts that emitted metadata under the fixture's explicit task assumption. No source/BPF body or physical IRQ operation was executed by this diagnostic.

An independent source-only field baseline in `field-before.log` also reports complete memory-user information for atomic load, store and exchange expressions. These operations are represented by Clang `AtomicExpr`, rather than the `CallExpr` or assignment branches the producer previously retained. The source atomics were therefore absent from the event graph. The earlier uncommitted read-only pointer-storage draft had exposed the same AST omission; this repair is isolated from that broader binding change.

The existing CFG producer now emits one typed atomic memory event at each actual atomic CFG occurrence, retaining the AST operation, address and complete operand list, including memory orders. It does not classify builtin names or insert calls. The existing resource summary records that access at the corresponding action position and adds its existing unknown action. The existing pointer-use footprint withdraws private-memory assumptions for unmodeled atomic effects. The existing state-protocol projection keeps atomic syntax opaque and cannot claim complete memory users. Available source callees with atomic effects remain unresolved through the same call composition; no Native contract silently replaces the visible body.

Setup: Clang/LLVM 18, the existing source observer, summary tool, source IRQ/value fixtures, source field-user controls and unchanged C context checker. The selected compiler inputs under `/var/tmp/verifier-atomic-source` contain the narrow atomic change with committed binding/resource code; remaining pointer-storage changes are excluded. The one workspace build directory is `/workspaces/VERIFIER-inputs/build`; reusable baseline and final source/facts/types/LLVM/checker inputs are retained under `build/f8-atomic-inputs`.

| Focused check | Result | Raw evidence |
| --- | --- | --- |
| Valid baseline source restore | Expected failure: omitted effect admitted as preserved IRQ | `before-valid.log`, `before-checker.log` |
| Isolated baseline atomic field users | Expected failure: memory users reported complete | `field-before.log` |
| Selected source/effects production builds | Pass | `build-source.log`, `build-effects.log` |
| Source/context unit controls | Pass, 18.04 s | `unit-final.log` |
| Real KVM unchanged metadata checker | Pass, 30.52 s | `kvm-final.log` and guest output |
| Existing Lean context/resource targets | Pass unchanged | `lean.log` |

Raw evidence above is under `results/verifier-f8-source-atomic-effects`. The final controls include atomic store, exchange, fetch-and, compare-exchange, a source helper and C11 atomic expressions. They retain typed accesses and operands, mark source resource effects incomplete and emit no context certificate. Isolated scalar-record field controls retain atomic source users and refuse complete memory-user/protocol facts. Existing saved-flag, private scalar helper, cleanup, IRQ transition, conservative entry-root and immutable callback controls remain checked. Ordinary and observed LLVM remain equal.

The valid baseline assertion stops at the direct atomic-store case; it does not execute every later negative assertion. The separate diagnostic reads the retained producer output for the other saved-flag forms and checks their emitted metadata on the host. Initial `before.log` lacked an explicit fixture root and demonstrated only an incorrectly complete effect summary; `before-rooted.log` is a fixture compilation error from a mismatched function-pointer field. The corrected designated binding precedes `before-valid.log`. These initial attempts are retained and are not final execution evidence.

KVM uses retained Linux 7.1.8 `/workspaces/ptview-inputs/bzImage`, SHA256 `4614ffdc4138fe7da7af76978483884c64fff64c3cd4afa57267bd740d58bc0b`. The guests execute the unchanged C metadata checker on emitted supported context graphs. Absence of an atomic source certificate and field-user completeness are host source assertions. No atomic/IRQ synthetic source or BPF body executes in the guest. The Lean targets build unchanged; no atomic/AST/CFG/value/code-generation correspondence theorem is added.

Limits: atomic loads are also conservative until their semantics are modeled. This repairs a missing-event safety boundary; it does not prove atomic read/write authority, ordering, inter-thread behavior, reference counts or lifetime. Complete source/CFG/call/Native/MC and code-generation correspondence remain premises. Physical entry kind and sleepability from kernel dispatch sites, mutable callback pools, saved-token ownership and full F8 remain open. No whole-image gain or performance claim; graph cost is unmeasured. No verifier/JIT/checker rule, kernel/gitlink, code tier, ordinary call path, new runtime operation or wrapper changed. No full test suite, census, audit, readback or coverage run was performed.

Conclusion: source atomic effects are now explicit obligations rather than silently preserved state. The omitted-write restoration certificate and complete-memory-user claims are withdrawn through the existing source analysis.
