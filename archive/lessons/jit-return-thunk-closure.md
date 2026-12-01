# JIT return thunks belong to the emitted dependency closure

A verified constant-return function can acquire an external machine-code target when the stock JIT emits a mitigation return sequence. Treating its source call graph as the complete bootstrap dependency graph can leave even that function unable to return.

## What happened

On 2026-10-10 [dd85033f](https://github.com/eunomia-bpf/ebpfos/commit/dd85033f) recorded a two-instruction BPF component producing 31 JIT bytes in the mitigation-enabled guest. The measured final target was `retbleed_return_thunk`; copying the exact text to an early guest without that binding produced `KVM_EXIT_SHUTDOWN` (exit 8). A different image without mitigations emitted a self-contained 27-byte RET version. [The linking report](../experiments/proto/archive/native-abi/bootstrap-jit-linking/README.md) retains the real image/build identity and `results/px3-bootstrap-linking-20261010-02/` exact bytes, runtime address, symbol and raw failure.

The earlier [b20b7e5b](https://github.com/eunomia-bpf/ebpfos/commit/b20b7e5b), 2026-09-19, had already found a RETHUNK omission while testing placed JIT text: the first run reached the middle of `call_depth_return_thunk` with the intended result in RAX. Its later bounded placement result is historical evidence, not a permitted product text rewriter. This documentation workstream reran neither experiment.

The [whole retained placement README](https://github.com/eunomia-bpf/ebpfos/blob/576616097509c7ac365c150e34476e694f218d14/tests/jit-placement-execution/README.md) makes the earlier failure explicit: CONFIG_MITIGATION_RETHUNK emitted an epilogue jump to kernel text, and moving it without rebinding entered an INT3 in the middle of call_depth_return_thunk although RAX already held the correct result. The corrected four-vCPU KVM fixture at `results/jit-placement-execution-kvm-20260919/` reported 100 bytes, four relocations, two exception entries and normal return/witness 16,385/4,001; its wild arena access recovered with return/witness 1/1. This was a modified-kernel live-JIT-copy experiment, not Linux fault-equivalence or current loader evidence. The [October 1 K delta](https://github.com/eunomia-bpf/ebpfos/blob/554d10ef3b23855b2509b8b05cb8946f600d1532/configs/KERNEL-DELTA.md) records removal of that placement/relocation/fault path. The September execution is entered at retirement, not redated as a new October run.

## Root cause

The JIT and configured CPU mitigation policy introduce machine-code dependencies after the BPF call graph is formed. Relative displacements also depend on the final instruction address.

The epilogue's external relative jump was omitted from the movable-code dependency description. Inference: checking the computed return value before completing the return path would have missed the failure. The historical same-kernel placement also assumed absolute operands and symbols already resolved; it did not establish cross-image relocatability. [Whole placement report](https://github.com/eunomia-bpf/ebpfos/blob/576616097509c7ac365c150e34476e694f218d14/tests/jit-placement-execution/README.md).

## Options and trade-offs

A source-only closure is inexpensive but omits emitted dependencies. Disabling mitigations can simplify a diagnostic, but changes the configured Linux and cannot be a product fix. Accounting for final-address bindings and all emitted dependencies takes loader/compiler effort and preserves the source image’s policy. It fits P1/P8/P9 without a private JIT, code cache or bytecode rewriting. No timing or whole-image admission gain follows from these small tests.

Rebinding the epilogue in that diagnostic repaired a real emitted dependency but required final-address and exception metadata work. Checking RAX alone is cheap and cannot establish return to the caller. Disabling mitigations changes the configured Linux path; transplanting text across images adds further unresolved dependencies and is not a current product strategy. Today's compiled bootstrap must include the actual stock-JIT/mitigation dependency closure without reviving a private text mover or cache. The recorded placed result establishes the bounded diagnostic, not a performance gain or whole-image boot. [Historical limits](https://github.com/eunomia-bpf/ebpfos/blob/576616097509c7ac365c150e34476e694f218d14/tests/jit-placement-execution/README.md), [retirement](https://github.com/eunomia-bpf/ebpfos/blob/554d10ef3b23855b2509b8b05cb8946f600d1532/configs/KERNEL-DELTA.md).

## Decision and rule location

[Design Bootstrap and P1/P8/P9](../../docs/design.md) own the complete handoff dependency; [CONTRIBUTING.md](../../CONTRIBUTING.md) prohibits a project-specific JIT/cache and weakening admission. The diagnostic identifies a dependency, not an implemented relocatable loader.

## Notice it early

Inspect the actual emitted call and return targets in the real mitigation-enabled guest before declaring a component self-contained.

Follow the actual call through its return sequence and observe the caller's continuation, rather than stopping at the callee's result register. Decode external return targets and their displacements under the measured mitigation configuration. [Observed right-result/wrong-return failure](https://github.com/eunomia-bpf/ebpfos/blob/576616097509c7ac365c150e34476e694f218d14/tests/jit-placement-execution/README.md).

## Related lessons

[bootstrap code and loader dependencies](bootstrap-code-and-loader-dependencies.md), [exception table types](exception-table-types.md), [configured machine features](configured-machine-features.md).
