# Direct Source entries use the production BPF backend

## Question

Does the Source component compiler preserve the C entry calling convention by default, so a component can publish its actual function body without an added entry adapter?

## Setup

The existing Source compiler, batch driver, component packager, image loader and `constant_results` KVM function check are used. The guest is Linux 7.1.8+ #5 from AOTDEMO's prepared component image, built on 2026-10-31 at 19:49:20 UTC. Its per-view mapping support is enabled. The fixture is rebuilt against that guest's headers and BTF, using the existing native encoder. The available retained symbol export file supplies modpost names; the real guest still resolves module symbols and checks its layout on insertion. The module loads successfully.

The supplied catalog keeps the changed result getter inside its native caller's component. The original getter returns its argument; Source adds 300. Native optimization erased that call in the original caller. The selected caller must therefore be republished. Source is the same configured input retained by the returned-argument PoC, and the prepared program is the actual `v_ops_step` function. The ordinary private call to `v_ops_constant_result` remains. There is no load-only entry function.

The production default now names the existing `bpf-codegen`, built against modified upstream LLVM, instead of stock `llc-18`. This backend emits its `bpf:stack-args` BTF frame contracts for the entry and its members. The verifier and JIT already implement those contracts; no new kernel, JIT, verifier, padding, wrapper or runtime check is added. Explicit compiler selection remains supported. Host packaging/storage diagnostics name stock LLVM explicitly because they do not establish native entry execution.

The positive is prepared through `compile_components` without a `codegen` argument, with the existing production executable on the configured PATH. The negative explicitly selects stock LLVM with the same source, driver, packager, module, loader and guest. Commands, compiler identity, prepared manifests and original receipts are retained under `results/autobind-l9/direct-entry/`.

## Results

| Check | Result |
|---|---|
| Focused Source packaging, callable identity and native-storage host controls | Pass; host diagnostics only. |
| Stock LLVM on the matching mapping guest | Object emission succeeds. Normal verification rejects R1 as a context pointer at the scalar call. Trusted retry loads, but operations publication rejects the incompatible entry prototype with `-EPROTOTYPE`; nothing is published. |
| Explicit modified upstream backend on the matching mapping guest | Pass; direct Source entry verifies, publishes and restores. |
| New default backend, with no compiler override | Pass; actual Source getter/caller receipts are verified. The ordinary direct-call result is 337 during selection and 37 after rollback; the unchanged method stays 49. Code/table mapping, original table address and original native bytes controls pass. Module unload succeeds. |

The old retained #62 guest also rejected the direct contract despite frame tags being present in both the emitted object and the kernel-loaded BTF. Its precise frozen-kernel cause was not established. A newer verifier-only guest lacked per-view mappings and rejected the old fixture layout before the entry test. Those failures remain raw evidence, not passing runs. The successful comparison uses the same prepared mapping guest and freshly matching module for both compilers.

## Limits

This proves direct entry verification and publication for the supplied changed-member component, not all native ABI shapes or a whole-kernel instruction-cost claim. It removes reliance on the retained context-entry producer for this check. The earlier complete raw-Source holder-graph result remains a separate experiment. The real ext4/socket/scheduler and public work-constructor container experiments remain separate too. Reused deferred-object origin, mutable holder coherence and precise graph release remain open; L9 is not finished and L5 has not started here.

## Conclusion

Successful stock LLVM emission is insufficient for a direct native C entry. The shared Source compiler now defaults to the existing production backend that supplies the calling-convention records the verifier and JIT need. On a matching mapping guest, the actual Source entry verifies and switches through the existing publication path, with rollback and no entry adapter.
