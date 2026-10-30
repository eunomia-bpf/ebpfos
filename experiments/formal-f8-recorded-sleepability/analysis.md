# Preserve recorded source entry sleepability

Question: does a recorded task execution kind establish permission to sleep, and does the source join retain a separately recorded permission through callers?

The baseline serializer hardcodes `sleepable = task`. The shared domain input records only `task`, yet the emitted contract has only the sleepable state. `before.log` reproduces the missing non-sleepable alternative; the first assertion stops there. `before-checker.log` confirms that the unchanged C checker accepts the emitted sleeping graph with its inferred true permission. No sleeping body, BPF body or physical context switch executes. This demonstrates missing contract information, not execution under a measured non-sleepable kernel entry.

The existing C and Lean context states already represent kind and sleepability separately. The shared `SourceDomains` reader now preserves their pairs. An `entry_contexts` item may record `{kind, sleepable}` with a Boolean permission; a legacy kind string or object without that field leaves permission unknown. Complete alternatives union as pairs through the existing finite closure, including recursive edges. Unknown, partial or malformed facts retain every possibility. The kind-mask view remains available for existing consumers, including interrupt sharing. The source join exports `context_states` and `root_context_states` alongside it. The generated entry header remains a kind summary and confers no sleepability.

The existing certificate builder emits the recorded pair at every state in the composed source graph. Root ownership checks use the full pair rather than collapsing all entries of the same kind. No unlock, source diagnostic, callback spelling or task label grants sleep permission. No second closure or binding discovery was added. The finite Boolean product is the existing context state's type, not a call-depth or exploration limit.

Setup: Clang/LLVM 18, the existing shared binding-domain/source resolver, summary tool, source graph composition and unchanged C checker. The observer from the preceding selected atomic-effect build is unchanged and retained. The effects tool is built with its existing production recipe from exact selected inputs under `/var/tmp/verifier-sleepability-source`; the older pointer-storage draft is excluded. One workspace build directory remains at `/workspaces/VERIFIER-inputs/build`. Baseline and final source facts, profiles, derived metadata and checker inputs are retained under `build/f8-sleepability-inputs`.

| Focused check | Result | Raw evidence |
| --- | --- | --- |
| Baseline kind-only task permission | Expected failure: only sleepable emitted | `before.log`, `before-checker.log` |
| Selected effects production build | Pass | `build-effects.log` |
| Source/context units | Pass, 17.23 s | `unit-final.log` |
| Binding graph's actual test main | Pass | `binding-graph.log` |
| Real KVM unchanged metadata checker | Pass, 37.50 s | `kvm-final.log` and guest output |
| Existing Lean context/resource targets | Pass unchanged | `lean.log` |

Raw evidence above is under `results/verifier-f8-recorded-sleepability`. Controls retain explicit non-sleepable and sleepable task entries through direct callers/callees; kind-only strings and objects keep both alternatives. A sleepable task and non-sleepable boot alternative remain correlated at joins. Alternatives from separate records union without replacing each other. Partial and malformed permission facts stay unknown. Recursive call edges preserve the same context pairs, while recursive resource summaries remain unresolved and emit no certificate. Neutral unknown-root controls still pass; sleep under a non-sleepable contract is rejected. Existing IRQ/value/atomic/cleanup and immutable callback controls remain checked, with ordinary/observed LLVM equality unchanged.

The controlled source fixtures now record their assumed sleepability explicitly. These values describe test environments and are not a production root registry. Unknown-context fixture labels include sleepability so the guest checks each distinct state instead of overwriting alternatives with the same kind/IRQ label.

KVM uses retained Linux 7.1.8 `/workspaces/ptview-inputs/bzImage`, SHA256 `4614ffdc4138fe7da7af76978483884c64fff64c3cd4afa57267bd740d58bc0b`. Guests execute the unchanged C metadata checker only; no synthetic source/BPF/sleep/CLI/STI body executes. The checker still requires an eligible kind, sleep permission, enabled IRQs and appropriate held resources before sleep. Lean targets build unchanged; there is no new producer or physical-entry correspondence theorem.

Limits: the current production binding reader still marks physical kernel entry kind/sleepability facts incomplete. Source/binding/CFG/Native/MC and code-generation correspondence remain premises. This step does not close REVIEW-003's positive physical dispatch inference or MEASURE-owned matched `program_context` parity. Preemption-state transitions, mutable callback bindings, reference/full lifetime and full F8 remain open. No whole-image gain or performance claim; graph cost is unmeasured. No verifier/JIT/checker rule, kernel/gitlink, code tier, new runtime operation or ordinary call path changed. No full suite, census, audit, readback or coverage run was performed.

Conclusion: task kind no longer manufactures sleep permission. Recorded source context pairs survive the shared call closure and reach the existing checker; unknown permissions remain obligations.
