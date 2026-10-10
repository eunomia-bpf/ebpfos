# A store-only BPF probe still needed a defined return register

A diagnostic focused on memory stores still needs to satisfy the entry’s return-value ABI. Ignoring R0 because the intended oracle is a shared-memory word caused an independent verifier rejection that the earlier failed case had masked.

## What happened

On 2026-09-19 [4ec6c54c](https://github.com/eunomia-bpf/ebpfos/commit/4ec6c54c) records P2 exiting without setting R0 and rejecting as `R0 !read_ok`. This appeared after the first arena-echo case was repaired. Setting a defined return value let the probe judge the actual store through its shared-memory word. `results/arena-echo-corrected-kvm-20260919/` preserves the intermediate rejection and `...-v2/` the passing historical KVM run. This lane did not rerun it.

## Root cause

The probe’s intended observable effect and the BPF entry’s mandatory return contract were treated as interchangeable.

## Options and trade-offs

A memory-only oracle is appropriate for a store but does not remove the entry ABI. Defining an irrelevant diagnostic return adds one small instruction and satisfies the unchanged verifier contract. Relaxing verifier read tracking would conceal a real undefined-output bug. This preserves the intended store semantics; it is no source-function admission or product performance result.

## Decision and rule location

The probe owns its entry return definition; [AGENTS.md](../../AGENTS.md) keeps verifier semantics unchanged and retains raw failures. [Design P4](../design.md) requires defined source outputs.

## Notice it early

Load each fixture independently and inspect every exit’s return register even when correctness is judged through another output.

## Related lessons

[test run return width](test-run-return-width.md), [privileged stack reads](privileged-stack-reads.md), [workload oracle boundaries](workload-oracle-boundaries.md).
