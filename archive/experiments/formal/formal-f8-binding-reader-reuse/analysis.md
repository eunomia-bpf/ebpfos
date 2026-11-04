# Shared binding reader reuse

Question: can the existing generic BTF binding-point reader supply the entry inventory to other consumers without a second BTF classifier?

The implementation moves the existing BTF geometry reader into the existing `btf/source_bindings.h` module. Its `BTFBindings::entries()` enumerates every BTF function, retaining duplicate names and all BTF IDs. `binding_points.cpp` uses that same API alongside its existing source/debug inventory. Callback and operations-pointer traversal is unchanged. No execution context or ownership is inferred from an interface name.

Setup: Clang/LLVM 18, existing source discovery fixtures, and the retained Linux 7.1.8 image `/workspaces/ptview-inputs/bzImage`. The existing KVM test runs the static discovery tool against `/sys/kernel/btf/vmlinux` and the freshly compiled `runtime/tests/binding_source.c`. One `/workspaces/VERIFIER-inputs/build` is retained.

| Check | Result | Evidence |
| --- | --- | --- |
| Focused source/BTF discovery unit | Pass, 6.02 s | `results/verifier-review-entry-bindings/unit-discovery.log` |
| Static discovery build | Pass | `results/verifier-review-entry-bindings/build-discovery.log` |
| Real KVM discovery | Pass, 15.72 s | `results/verifier-review-entry-bindings/kvm-discovery-final.log` and guest raw output |

The first KVM invocation supplied an older retained source fixture which lacked a newly required inline member. It failed `StopIteration`. The final invocation rebuilt the current fixture before the guest; the failed invocation is retained. This was an input mismatch, not a BTF-reader defect.

Limits: this step establishes a shared discovery API only. REVIEW-003 and REVIEW-004 remain open: the F8 named context classifier and its separate context graph have not yet been removed. Neither BTF shape nor callback registration proves an execution context. No kernel, verifier, runtime call path, context-checker or tier changes; no full test suite, coverage, census, execution-context proof or whole-image gain is claimed.

Conclusion: the existing generic discovery implementation is now reusable directly. The next change must consume it from the shared binding-domain analysis and remove F8's independent root/context classification.
