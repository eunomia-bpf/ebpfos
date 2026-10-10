# JIT return thunks belong to the emitted dependency closure

A verified constant-return function can acquire an external machine-code target when the stock JIT emits a mitigation return sequence. Treating its source call graph as the complete bootstrap dependency graph can leave even that function unable to return.

## What happened

On 2026-10-10 [dd85033f](https://github.com/eunomia-bpf/ebpfos/commit/dd85033f) recorded a two-instruction BPF component producing 31 JIT bytes in the mitigation-enabled guest. The measured final target was `retbleed_return_thunk`; copying the exact text to an early guest without that binding produced `KVM_EXIT_SHUTDOWN` (exit 8). A different image without mitigations emitted a self-contained 27-byte RET version. [The linking report](../../experiments/proto/bootstrap-jit-linking/README.md) retains the real image/build identity and `results/px3-bootstrap-linking-20261010-02/` exact bytes, runtime address, symbol and raw failure.

The earlier [b20b7e5b](https://github.com/eunomia-bpf/ebpfos/commit/b20b7e5b), 2026-09-19, had already found a RETHUNK omission while testing placed JIT text: the first run reached the middle of `call_depth_return_thunk` with the intended result in RAX. Its later bounded placement result is historical evidence, not a permitted product text rewriter. This documentation lane reran neither experiment.

## Root cause

The JIT and configured CPU mitigation policy introduce machine-code dependencies after the BPF call graph is formed. Relative displacements also depend on the final instruction address.

## Options and trade-offs

A source-only closure is inexpensive but omits emitted dependencies. Disabling mitigations can simplify a diagnostic, but changes the configured Linux and cannot be a product fix. Accounting for final-address bindings and all emitted dependencies takes loader/compiler effort and preserves the source image’s policy. It fits P1/P8/P9 without a private JIT, code cache or bytecode rewriting. No timing or whole-image admission gain follows from these small tests.

## Decision and rule location

[Design Bootstrap and P1/P8/P9](../design.md) own the complete handoff dependency; [AGENTS.md](../../AGENTS.md) prohibits a project-specific JIT/cache and weakening admission. The diagnostic identifies a dependency, not an implemented relocatable loader.

## Notice it early

Inspect the actual emitted call and return targets in the real mitigation-enabled guest before declaring a component self-contained.

## Related lessons

[bootstrap code and loader dependencies](bootstrap-code-and-loader-dependencies.md), [exception table types](exception-table-types.md), [configured machine features](configured-machine-features.md).
