# REVIEW-010: one operations-map creator

## Question

Can BTF operations preparation use the existing raw operations-map API without duplicating its attributes?

## Setup

`rt_btf_operations_prepare` still resolves the provider VAR, type and allocated extent, then calls `rt_operations_map_create`. The duplicate libbpf map-create options are removed. Because the shared API uses the raw syscall convention, preparation converts a failed create to negative errno, retaining its previous caller-facing error convention. FD reuse errors and descriptor closing retain their behavior.

The existing BTF-slot unit suite includes a new preparation control that checks delegation, resolved VAR/type/size, creation errno, reuse error and descriptor release. A real KVM guest uses the retained matched image and fixture module at `/workspaces/autobind-inputs/default-callables/`. The freshly compiled controller resolves the module's actual `v_ops_callbacks` storage, calls the changed preparation function and real shared syscall creator, and checks the created kernel map's type/size and descriptor closing. The reuse observer inspects the real FD instead of loading a component; it does not simulate map creation. Controller source/binary remain under `/workspaces/AUDIT-inputs/build/review010`; raw output is under `results/review-010/`.

## Results

| Control | Result |
|---|---|
| BTF slot and preparation unit suite | 11 passed |
| Initial minimal-image fixture | Chosen core VAR was absent; failed attempt retained |
| Matched module-variable KVM fixture | Passed: actual kernel operations map created through the existing creator; descriptor released |

## Limits

The KVM control creates and inspects a real operations map but does not load or replace a component. Its reuse observer is a test hook, while unit controls separately retain reuse error behavior. No new kernel build, measurement or full make test was run. The initial missing-VAR fixture is not a compiler or verifier rejection.

## Conclusion

REVIEW-010 is fixed: component and image preparation share the existing operations-map creator, with their BTF resolution and error/FD semantics retained. Focused unit and real KVM controls pass.
