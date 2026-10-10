# A context field address was not an allowed map-key pointer

A readable context field does not imply its address is an allowed pointer argument to a BPF helper.

## What happened

On 2026-07-28 [4372726a](https://github.com/eunomia-bpf/ebpfos/commit/4372726a) records a modified-kernel KVM policy load rejecting `bpf_map_lookup_elem(..., &ctx->cgroup_id)` with `dereference of modified ctx ptr R2 off=16 disallowed`. Physical nginx controls passed, but service execution never began. Raw: `results/experiments/service-config-rotation-preflight/20260728T-service-config-rotation-v2-preflight-v1/`.

The [V2 attempt 2](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-service-config-rotation-v2-preflight-attempt-2.md) reached attachment after copying cgroup_id to a stack key, then timed out during service readiness. Admission of this repaired custom-hook policy establishes only that helper argument fix; it does not establish service rotation or today’s stock admission of a Linux closure.

## Root cause

The helper contract did not accept that offset context pointer as a map-key memory pointer.

## Options and trade-offs

Copying the defined cgroup ID into a local scalar and passing its stack address preserved the lookup with one small copy and little effort. Weakening context-pointer rules would be unsound. The historical policy fix illustrates P3/P4’s verifier-shaped, source-faithful code; it does not authorize automatic copying of arbitrary kernel objects.

## Decision and rule location

The historical policy uses the local key. Current stock-verifier semantics remain in [AGENTS.md](../../AGENTS.md) and [design Verification](../design.md).

## Notice it early

Check the helper’s accepted pointer class, not only whether the source field can be read.

## Related lessons

[syscall prototype context](syscall-prototype-context.md), [pointer roundtrip origin](pointer-roundtrip-origin.md).
