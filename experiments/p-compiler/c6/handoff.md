# LLVM native-sequence handoff

The generic producer is `/workspaces/inlineasm-inputs/build/bpf-codegen`.
`/workspaces/inlineasm-inputs/bpf-codegen` points there for consumers. The sole
build tree is `/workspaces/inlineasm-inputs/build`; superseded builds were removed.
The default upstream LLVM patch pipeline reproduces this build.

The version-1 [format](../../../runtime/link/native-sequence.md) is unchanged.
The register masks feed ordinary JIT register-use accounting, including hidden
callee-saved clobbers. Compiler output copies precede every external goto and
scratch restore. A statement may have no inline text bytes and still carry
section records.

The shared C source and KVM driver are in `runtime/tests/fixtures/inlineasm_cases.h`
and `tools/componentizer/whole_kernel/native_sequence_kvm.py`. The focused checks
pass against native execution. They do not supply coverage or image acceptance;
MEASURE owns those results. [PoC report](analysis.md).
