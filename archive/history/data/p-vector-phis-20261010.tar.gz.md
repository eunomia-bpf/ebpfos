# Packed vector state and scoped crypto compilation

Recorded from `results/p-vector-phis-20261010.tar.gz`; the [initial directory](p-vector-phis-20261010.md) captured only baseline preparation. The archive references configured original Linux assembly objects/image ELF and canonical October 6 IR/BTF/image in place. LLVM 18.1.3, baseline MC `b26af5300` and the `wk-20261010T110731Z` lowering stages identify the compiler experiment. No whole-IR batch or original crypto-function execution ran.

Packing adjacent SIMD dwords into i64 SSA slots changes compiler spilling while preserving the MC computations. The [outcomes](p-vector-phis-20261010.tar.gz.outcomes.csv) retain baseline/candidate scoped loads and separate fixture execution. `blake2s_compress_avx512` moves from stack-limit code generation failure to an emitted object, then stock canonical KVM rejects nullable-pointer arithmetic. `sha256_transform_rorx` still fails the unchanged stack limit. Other previously compiled crypto bodies retain pointer-provenance or unresolved SHA helper failures; none of these scoped bodies gains admission.

The separate loop-carried vector fixture has canonical stock admission and matched native/BPF KVM outputs. BPF execution uses the existing `070ca0e24` image rather than the canonical admission image. Observables include lane shuffles, aliases, scratch reuse, upper-lane clearing, saturated shifts, unaligned/overlapping storage, output guards and RORX flags. Host vector controls remain diagnostics. This fixture does not execute the original crypto bodies or prove every SIMD instruction.

The [driver diagnostics](p-vector-phis-20261010.tar.gz.driver-diagnostics.csv) retain the initial script syntax failure, missing-BTF setup and complete saved `all.log`; the latter resolves the original reader's bounded-text hold. Baseline/candidate assembly census reports are identical and explicitly unmeasured for admission; compiler representation changes occur later than that census. Original CSVs in the [index](INDEX.md) preserve their function census and failure messages.

Current assessment: a source-faithful representation experiment whose scoped compile gain still meets a pointer barrier. Actual allocated frames and spills matter more than source word counts. The [assembly/vector lesson](../../lessons/assembly-stack-and-vectors.md) records this trap and the [owner CSV](../../../experiments/p-asm-files/vector-phis-20261010.csv) retains frame/spill data. Budget increases or unproved per-CPU storage are not justified; no WK gain or eBPF kernel boot follows.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
