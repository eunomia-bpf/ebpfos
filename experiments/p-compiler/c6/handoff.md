# COMPILER native-sequence handoff

COMPILER owns the combined INLINEASM and ASMJIT work. The current producer is
`/workspaces/asm-inputs/build/bpf-codegen`; its source input is
`/workspaces/asm-inputs/build/native-BPF`. The upstream LLVM patch pipeline
includes the same native-sequence rule, coordinated operand alternatives and
scalar accumulator, high-byte and legacy register classes. Empty architectural-register alternatives
are marked before BPF instruction selection.

Fixed AH/BH/CH/DH bindings retain their high-byte identity. The same producer
uses reusable LLVM per-invocation spill space and ordinary allocated carriers, recording the
whole-register effects for allocation and capturing high-byte outputs before
other result copies on every exit. The fixed high/low alias C control, normal
flag outputs and both goto paths pass the native KVM comparison in
`results/asm/fixed-high-kvm-reuse/`. The first combined native control was
unusable; its failed run and disassembly remain in the report. No JIT or wire
format change is needed.

Wide integers use LLVM's legalized register groups, with one binding row per
word. A 128-bit `A` operand uses the existing class in fixed RAX/RDX order;
scalar `A` keeps its previous alternatives. This avoids the word-role reversal
seen when the old width refusal alone was removed. Low-only/high-only unit
controls and the complete KVM comparison pass in
`results/asm/wide-pair-patch-kvm/`, including multiplication, read/write pair
goto paths and general wide registers. The JIT and binary record layout are
unchanged.

The version-1 [format](../../../runtime/link/native-sequence.md) is unchanged.
The x86 JIT and AOT exporter use the existing register mapping and shared Linux
section handling. Final native/AOT links place unmatched allocated sections
inside the native script's existing memory and BSS clear ranges; this fixes the
retained native and AOT boot failure without an executed check.

The shared-C native/JIT comparison, actual JIT exports, imported AOT module and
built-in AOT boot controls pass in KVM. Raw outputs are under `results/asm/`;
[config.json](config.json) records commands and prepared predecessor inputs.
The shared-C source is `runtime/tests/fixtures/inlineasm_cases.h` and its driver
is `tools/componentizer/whole_kernel/native_sequence_kvm.py`. The JIT/AOT driver
is `tools/aot/native_sequence_probe.py`.

Full repository tests and publication are recorded in the [PoC](analysis.md).
MEASURE alone measures the configured image. Unsupported register classes,
JIT relocation/frame forms and the dynamic section allocator's CONFIG_MODULES
requirement remain actual compiler/JIT limits; no tool screens functions ahead
of those decisions. Such failures retain the original whole function.

Native named stack/frame register intrinsics now share the existing JIT register
mapping with assembly operands; narrow reads and full-width self writes pass
the corrected shared-C KVM run in `results/asm/named-register-kvm-corrected/`.
The [named-register PoC](../c5-named-registers/analysis.md) records the native
test's nonstandard-stack annotation and IR-only reserved-register limits.

Non-GPR native clobbers now use the existing x86 MC register parser, including
empty architectural-clobber statements; ordinary empty compiler barriers remain
BPF. The saved patch rebuild, object controls and real packed-vector/full-memory
comparison pass in `results/asm/non-gpr-clobber-patch-kvm/`. The test harness
supplies Linux's FPU context for both oracles; no production helper is inserted.
Vector/floating-point SSA operands remain a separate actual backend limit.

Storage references now belong to STORAGE. After inline-assembly integration,
COMPILER works remaining actual backend failure classes using MEASURE records;
no storage changes, coverage run or temporary-agent STOP are part of this lane.

Storage-fault recovery rebuilt the same producer from the intact pinned source
cache. The fresh native/JIT comparison is `results/asm/backend-outcomes-kvm/`.
`backend-errors.patch` uses the shared producer's ordinary body-rejection
outcome for unsupported custom operations; it adds no operation lowering.
Compiler fix `2270e4c36f` and fixture repairs `eb8b828a06` are published on main.
The own full-suite retry in
`results/asm/make-test-backend-outcomes-recovery2.log` was interrupted without a
final receipt. Under the updated October 30 operator rule, run focused unit and
KVM controls before committing and pushing; do not run or wait for the full
suite. The coordinator runs it centrally each hour and routes regressions to
their originating lane, which fixes them first. Host controls ran during shared
pipeline consolidation; that common command module has since landed as
`08f70a567c`. Whole-image acceptance still belongs to MEASURE.
