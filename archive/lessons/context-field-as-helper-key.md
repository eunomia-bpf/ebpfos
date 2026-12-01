# A context field address was not an allowed map-key pointer

A readable context field does not imply its address is an allowed pointer argument to a BPF helper.

## What happened

On 2026-07-28 [4372726a](https://github.com/eunomia-bpf/ebpfos/commit/4372726a) records a modified-kernel KVM policy load rejecting `bpf_map_lookup_elem(..., &ctx->cgroup_id)` with `dereference of modified ctx ptr R2 off=16 disallowed`. Physical nginx controls passed, but service execution never began. Raw: `results/experiments/service-config-rotation-preflight/20260728T-service-config-rotation-v2-preflight-v1/`.

The [V2 attempt 2](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-service-config-rotation-v2-preflight-attempt-2.md) reached attachment after copying cgroup_id to a stack key, then timed out during service readiness. Admission of this repaired custom-hook policy establishes only that helper argument fix; it does not establish service rotation or today’s stock admission of a Linux closure.

The [complete policy and patch at 4372726a](https://github.com/eunomia-bpf/ebpfos/commit/4372726a790a2e9fccbbf4aa159d541f6a4714b9) show a HASH map keyed by `__u64` and a three-line repair: initialize `__u64 cgroup_id` from the input field, then pass `&cgroup_id` instead of `&ctx->cgroup_id`. This changes where the helper reads its eight-byte key; it does not change the map key's declared type, map contents or selected action. Other lookups already use a local event key or a constructed component key. The added report explicitly identifies the existing stack-scalar pattern as the valid alternative. [Whole source](https://github.com/eunomia-bpf/ebpfos/blob/4372726a790a2e9fccbbf4aa159d541f6a4714b9/bpf/policies/service_config_rotation.bpf.c).

The [whole attempt-1 report](https://github.com/eunomia-bpf/ebpfos/blob/4372726a790a2e9fccbbf4aa159d541f6a4714b9/docs/tmp/2026-07-28-service-config-rotation-v2-preflight-attempt-1.md) records source 7edc34a3, modified kernel bdc9a83e and release `7.1.0-rc7-gbdc9a83e3dfb`. It distinguishes libbpf's `-EACCES`, the structured attach case's errno 13 and the outer `kvm-launch-or-guest-command` status. Those describe the same failed load at different reporting layers, not three independent runs or a generic service failure. The service and state transitions had not started. The exact raw verifier stream was not independently recovered or rerun here, and that historical kernel commit cannot be read from the current kernel checkout; the operation and diagnosis remain attributed to the original report and source patch.

The [whole attempt-2 report at ac916d63](https://github.com/eunomia-bpf/ebpfos/blob/ac916d63aac8a310291b07c2a16ce1969d7aac4b/docs/tmp/2026-07-28-service-config-rotation-v2-preflight-attempt-2.md) records source 4372726a on the same modified kernel: load, attachment and policy scoping passed, and a master/worker started. Its later HTTP timeout supplies no rotation result. That later directory/worker-access diagnosis is explicitly inferred by the report from paths, modes and a live worker; zero published polling attempts do not supply a request-level EACCES. The separate [readable file versus directory search](readable-file-versus-directory-search-permissions.md) problem owns that setup boundary. No workload detail is newly expanded here.

## Root cause

The helper contract did not accept that offset context pointer as a map-key memory pointer.

## Options and trade-offs

Copying the defined cgroup ID into a local scalar and passing its stack address preserved the lookup with one small copy and little effort. Weakening context-pointer rules would be unsound. The historical policy fix illustrates P3/P4’s verifier-shaped, source-faithful code; it does not authorize automatic copying of arbitrary kernel objects.

The error is scoped to this modified context pointer at offset 16 and this helper. It does not establish that every context pointer is forbidden to every helper; program type, argument contract, readable range and pointer class must be checked together. That scope follows from the [reported rejected call](https://github.com/eunomia-bpf/ebpfos/blob/4372726a790a2e9fccbbf4aa159d541f6a4714b9/docs/tmp/2026-07-28-service-config-rotation-v2-preflight-attempt-1.md). Copying this defined scalar initializes the exact key memory the helper reads. It is not an alternative to typed direct access for arbitrary kernel objects, nor evidence that copying atomics, device fields or concurrently changing state preserves Linux behavior.

The source adds a local scalar but the two reports retain no paired disassembly, final stack-frame delta or lookup timing; a fixed instruction or performance cost is therefore unmeasured. For today's [C++ compilation and single-memory architecture](../../docs/design.md), the useful choice is a generic, source-faithful argument lowering where the actual stock helper ABI requires it. Adding wider context authority or per-call object copy/writeback would change that architecture and is not authorized by this historical policy repair. [Coalesced context stores](coalesced-context-stores.md) illustrates the independent instruction-width obligation: legal direct field access and legal helper key memory are different facts.

## Decision and rule location

The historical policy uses the local key. Current stock-verifier semantics remain in [CONTRIBUTING.md](../../CONTRIBUTING.md) and [design Verification](../../docs/design.md).

## Notice it early

Check the helper’s accepted pointer class, not only whether the source field can be read. Preserve the failing argument register, offset, declared key size and initialization path; then distinguish a successful load from later attachment or workload readiness. Comparing a readable field with its initialized local-key copy is a proposed early diagnostic, not a new control run by this workstream.

## Related lessons

[syscall prototype context](syscall-prototype-context.md), [pointer roundtrip origin](pointer-roundtrip-origin.md).
