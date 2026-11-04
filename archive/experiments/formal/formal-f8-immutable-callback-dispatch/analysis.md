# Immutable callback effects at source dispatch points

Question: can source context/resource composition resolve a call through an immutable callback cell using the existing shared binding and operations-table readers, while preserving effects at the actual dispatch point?

The baseline leaves `direct_dispatch` unresolved even though its global callback cell is immutable and initialized to an available source body. `before.log` reproduces that first positive failure. The assertion stops there; it does not demonstrate all subsequent negative controls on the baseline.

The existing operations-table reader now exports its storage size, address space, linkage, source unit, immutability and exact function definitions alongside its existing callback paths and bit offsets. Existing binding records retain their format. The shared source resolver in `binding_domains.cpp` matches direct typed global storage, nested dot members and constant array elements against those facts. It requires immutable nonvolatile non-interposable storage, matching source/LLVM coordinates and a unique available same-unit definition with the actual fixed C prototype. Dynamic indexes, pointer-based storage, explicit casts, incompatible prototypes, unavailable/interposable definitions and inconsistent or ambiguous facts remain unresolved. This is a source-certificate obligation; it adds no pre-compiler function rejection.

The source producer records fixed function prototypes and array types through its existing typed value representation. It does not inspect initializer names or walk initializers again. Resource composition, pointer-use closure and source context propagation already use the shared resolver. They now see the same resolved callback. Existing source action graphs compose its effects at the actual call position, preserving caller IRQ/lock state, intermediate actions and source duties. No new resource action, runtime call or interpreter was added.

This is a step toward the actual dispatch-site part of REVIEW-003. It does **not** derive physical entry kind or sleepability. All discovered roots still retain every supported kind unless an independently complete domain fact exists. The new fixture uses the actual shared LLVM reader, without explicit test kind labels. No function, API or record spelling grants a context. REVIEW-004's shared discovery/resolution path remains the single implementation.

Setup: Clang/LLVM 18, the existing observer, operations/binding readers, source summary tool and unchanged C context checker. Exact selected producer inputs were built using the existing production shell recipes under `/var/tmp/verifier-dispatch-source`; older pending pointer-storage/atomic changes are excluded. One workspace build directory remains at `/workspaces/VERIFIER-inputs/build`. Reusable source, facts, types, LLVM, BTF object, domain graph and checker inputs are retained under `build/f8-immutable-dispatch-inputs`, with the baseline in `before`.

| Focused check | Result | Raw evidence |
| --- | --- | --- |
| Selected observer and effects production builds | Pass | `build-source.log`, `build-effects-exact-storage.log` |
| Source/context units | Pass, 28.02 s | `unit-final.log` |
| Standalone operations-table consumers | Pass, 14.55 s | `unit-operations-final.log` |
| Binding graph's actual test main | Pass | `unit-binding-graph-final.log` |
| Real KVM metadata checker | Pass, 30.89 s | `kvm-final.log`, guest output |
| Existing Lean context/resource targets | Pass unchanged | `lean.log` |

All evidence paths above are under `results/verifier-f8-immutable-callback-dispatch`. The candidate's first operations-table test run caught an output compatibility issue: adding proof data inside existing binding records changed their exact shape. The final producer keeps that data at table level; `unit-operations-initial.log` retains the failed intermediate check. The candidate callback check also passes in `unit-candidate.log`; the final checks above include the final weak-function and weak-table controls. `unit-first.log` and `kvm-first.log` predate the final exact-storage requirement and are intermediate evidence only.

Controls cover direct function-pointer globals, nested packed members and fixed array cells. An IRQ assertion reached after CLI succeeds under the caller's resulting IRQ state; the same dispatch with IRQ enabled is rejected. A callback that sleeps after CLI is rejected. Mutable, volatile, pointer-based, dynamically indexed, explicitly cast, prototype-mismatched, missing and weak targets produce no certificate. Altered layout and duplicated table facts cannot select a target. Ordinary and observed LLVM are equal. Existing unknown-root, IRQ transition and saved-flag controls remain checked.

KVM uses retained Linux 7.1.8 `/workspaces/ptview-inputs/bzImage`, SHA256 `4614ffdc4138fe7da7af76978483884c64fff64c3cd4afa57267bd740d58bc0b`. The guests execute the unchanged C metadata checker only. No synthetic callback/source/BPF body or physical CLI/STI instruction runs. Absence of a certificate for unknown targets is a host source assertion. The Lean targets are unchanged; no new AST/LLVM/table/prototype/call-composition correspondence theorem is claimed.

Limits: complete source CFG/call effects, exact configured source and Native bodies, typed layouts/prototypes and source-to-LLVM-to-image correspondence remain premises. Cross-unit callback binding, mutable callback pools, general loaded pointers, physical kernel dispatch kind/sleepability, ownership/reference/full lifetime and full F8 remain open. Const LLVM storage is a compiler premise, not proof against external kernel patching. General table-copy eligibility is separate from immutable-cell resolution. There is no whole-image admission or gain claim; graph cost is unmeasured. No verifier/checker/JIT rule, kernel/gitlink, runtime wrapper or ordinary call path changed. No full test suite, census, audit, readback or coverage run was performed.

Conclusion: immutable callback cells can now feed the existing source action composition at their dispatch sites through the shared binding/table implementation. Unknown bindings remain explicit obligations, and precise physical entry contexts still require further source facts.
