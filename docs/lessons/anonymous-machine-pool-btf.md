# Anonymous machine constants need complete data descriptions

LLVM can turn address-insignificant constants into anonymous machine tables.
The resulting BPF ELF can have an empty BTF DATASEC and two read-only sections
with the same name but different sizes. Libbpf can load their bytes without
retaining a usable map BTF description. AOT export then refuses the map
address even though its contents are immutable.

A3 reproduced this with the actual `bpf_int_jit_compile` export. The original pool
preparer described otherwise untyped allocations in Python. Approved AUDIT-002
moves this into the existing LLVM BTF emitter: otherwise untyped allocations
receive byte arrays of their real MC size, and existing typed DATASECs remain.
The target selects distinct names for distinct read-only allocations before
emission. The native data linker consumes compiler binding records and leaves
the entire BPF object, including BTF, unchanged. The existing source permission to
copy constants still applies; named storage with meaningful identity and
mutable storage receive no new copying permission.

The host pool controls and the complete retained export-failure class pass
KVM. These are load/export diagnostics, not a whole-image execution result.
The original failure and reproduction remain under
`results/aotall-a3/trusted-cfg-class-export/` and
`results/aotall-a3/machine-pool-reproduction/`; the class result is
[retained separately](../../experiments/aot/a3/machine-pool-results.csv).

The compiler repair and focused KVM native/AOT execution are retained in
[the compiler PoC](../../experiments/p-compiler/constant-pool-btf/analysis.md).
During code generation, `MCObjectStreamer::getAssembler()` exposes the actual
assembler; parser-facing `getAssemblerPtr()` can be null. Exact section extents
require initializing fragment layout order before MC layout. `BTFTypeInt`
accepts DWARF encodings, not BTF encoding numbers; the initial prototype crash
and corrected allocation-extent controls remain in that PoC's raw evidence.

The November 1 [rung-path follow-up](../../experiments/testclean/pool-compatibility/analysis.md)
found a producer/consumer mismatch: production preparation still emits object-path
sidecar keys, while prepared export plans use entry labels. A label-only helper
silently lost the former and broke the existing subset helper call. The shared
helper now normalizes object maps before batch selection and keeps existing
entry labels distinct. Focused host and real native32 export/link/execution
checks pass; this does not establish a completed rung image.
