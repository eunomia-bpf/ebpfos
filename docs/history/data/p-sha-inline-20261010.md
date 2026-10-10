# Inlining local opcode helpers retains SHA backend rejection

Recorded from `results/p-sha-inline-20261010/`. A C++ LLVM 18 host trial removes `noinline` and adds `alwaysinline` on local definitions carrying `ebpfos.asm.opcode`. The selected SHA-NI caller variant uses matching assembly input and frozen WK stages; canonical linker-map/input paths are referenced in place. The retained llc invocation targets BPF v3 and stops before prologue/epilogue insertion for MIR inspection.

The [backend outcomes](p-sha-inline-20261010.backend-outcomes.csv) show outlined and inlined SHA variants still exceeding the unchanged BPF stack limit. The original `sha256_finup_2x` caller remains blocked by unsupported stack arguments. The [pre-frame objects](p-sha-inline-20261010.pre-frame-objects.csv) preserve local allocations and spills by machine function; they are not a final allocated frame, admitted program or isolated register-allocation cause. Backend text suggesting larger budgets or per-CPU storage remains a diagnostic, not an approved repair.

Current assessment: this active diagnostic supplies no emitted/admitted gain, stock load or KVM execution. The extended [stack/vector lesson](../../lessons/assembly-stack-and-vectors.md) records the measured contrary result. Raw remains held for the producer's final assessment; no product inlining policy, native/BPF timing, original SHA execution or WK gain follows.

Storage, date and raw status are in the [index](INDEX.md). Young raw remains retained. No compiler or guest ran for this data review.

Reader inspection version: 11. Table format revision: 2. Key-data format revision: 2.
