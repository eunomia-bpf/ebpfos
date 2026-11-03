# Shared source binding graph

Question: can source context closure and resource-call composition resolve bodies through the existing binding-domain module, with one shared context propagation algorithm?

`binding_domains.cpp` now exposes its configured-source reader as a library. It owns local/external body resolution, source graph construction, source root-fact intake and finite context closure. Its LLVM graph reader uses the same propagation function. `derived_obligations.cpp` consumes the resulting functions and calls the same target resolver for resource graph composition; its former independent resolver and context worklist are removed. Source identities remain qualified by translation unit, and recursive edges need no depth limit.

Setup: Clang/LLVM 18; existing source/context unit fixtures and the existing KVM metadata-checker serializer. A synthetic source-input control distinguishes private bodies with identical spellings in separate units, unions shared callee contexts, preserves a recursive edge, and leaves an unreached body unknown. Its explicitly supplied task/NMI labels test the join; they are not physical-context discovery evidence. KVM uses the retained Linux 7.1.8 `/workspaces/ptview-inputs/bzImage`. One build directory remains `/workspaces/VERIFIER-inputs/build`.

| Check | Result | Raw evidence |
| --- | --- | --- |
| Production effects build | Pass | `results/verifier-review-shared-context-graph/build-effects.log` |
| Focused source/context units | Pass, 11.45 s | `results/verifier-review-shared-context-graph/unit.log` |
| Existing LLVM binding-domain controls, actual main() invoked | Pass | `results/verifier-review-shared-context-graph/ir-graph.log` |
| Real KVM source metadata controls | Pass, 30.68 s | `results/verifier-review-shared-context-graph/kvm.log` and guest raw outputs |
| Exact selected graph source with committed resource headers: production build | Pass | `results/verifier-review-shared-context-graph/build-selected.log` |
| Selected graph/private recursive body units | Pass, 1.25 s | `results/verifier-review-shared-context-graph/unit-selected.log` |
| Selected graph IRQ transition/blocking KVM metadata checks | Pass, 18.45 s | `results/verifier-review-shared-context-graph/kvm-selected.log` and guest raw outputs |

Limits: REVIEW-003 remains open. The old named source root producer is still present, and existing LLVM discovery also guesses root classes from names. This step only consolidates graph resolution/propagation; it does not establish physical entry kinds from actual kernel dispatch sites. REVIEW-004 is not declared closed until the generic binding-point/table-path integration replaces those roots. No checker, verifier, executable call path, kernel or formal rule changed; no whole-image gain, coverage, census, full suite, source/BPF-body execution or new correspondence theorem is claimed. KVM executes the unchanged C metadata checker only.

The shared working tree also retains older uncommitted pointer-storage/atomic-effect work. The first broad focused runs include that pending work. Before commit, the reviewed graph source was compiled with committed resource headers using the existing production recipe and a retained source-input snapshot under `/var/tmp/verifier-reviewed-graph-source`; the selected graph unit and KVM controls then passed against that binary. These final controls exercise unchanged IRQ transition/blocking fixtures and the new independent synthetic graph control. The source observer still contains the pending producer additions, which do not occur in these selected fixtures. This commit selects only graph changes and its independent test; it does not publish the pending pointer-storage milestone.

Conclusion: F8 now consumes the shared source graph and target resolver. Generic BTF/table root discovery and actual call-site context evidence remain the next review work.
