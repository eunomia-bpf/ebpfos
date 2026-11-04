# A REP word count did not establish a safe byte footprint

REP MOVSQ counts eight-byte elements in RCX, while a typed memory access needs a byte extent. Passing the word count as bytes underchecks the native operation; multiplying without an overflow proof can wrap a large extent into an apparently small one. Caller facts also disappear when the operation becomes a separately compiled helper. The [protected REP report and CSV](../../experiments/p-asm-files/BATCH.md) record this compiler boundary.

## What happened

On 2026-10-10, [b72ed528](https://github.com/eunomia-bpf/ebpfos/commit/b72ed528c2fc93521dfcd42dd1ab84b1841f35fe) added protected REP MOVSQ for Linux exception types 3/14. Initial controls relying on arbitrary caller bounds refused: the outlined helper's formal did not retain that range. The decoded shift in `rep_movs_alternative` establishes the needed local count bound. After register-state SSA and dead-computation cleanup, ScalarEvolution must show `count <= UINT64_MAX / 8`; the descriptor receives bytes, returns remaining words, and RSI/RDI advance by completed words times eight. [C++ lifter](../../tools/componentizer/plan/asm_function_lifter.h), [host controls](../../tools/componentizer/plan/test_asm_fault_rep.py).

Same-input all-120 lifting changes 34 definitions/39 unavailable to 35/38, with 47 aliases, one variant and 79 inline bindings unchanged. The actual `rep_movs_alternative` reaches codegen, which rejects its `{i64,ptr,ptr}` return ABI; there are zero original admissions. The separate family admits at 989 processed instructions and matches 1,024 native/BPF KVM pairs for counts 0–3 words, overlap, unaligned buffers, guards and five flags. Null destination and both eight-byte overruns reject. Actual page faults and machine-check recovery were not executed. LLVM 18.1.3 uses unchanged stock checks and matching L1 `070ca0e24`/BTF with 77 descriptors; this is not the canonical WK image. Raw `results/p-rep-word-20261010.tar.gz` retains initial controls, scoped failure and both guest logs. [Key CSV](../../experiments/p-asm-files/rep-words-20261010.csv).

## Root cause

The machine operation's progress unit and the verifier's access unit differ. The explicit overflow refusal and caller-bound failures are observed; inference from the implementation is that accepting a wrapped byte product would authorize less memory than the instruction can touch. A bound proved only at one caller cannot authorize all entries to the helper. [Implementation and boundary controls](../../tools/componentizer/plan/test_asm_fault_rep.py).

## Options and trade-offs

Keeping MOVSQ unsupported costs little and preserves the unresolved failure. Treating words as bytes or accepting a wrapped product is simple but loses memory safety and Linux effects. Clamping the count or using a byte-copy substitute changes progress, granularity or exception behavior. Raising budgets does not establish an extent. [Design P1/P3/P4](../../docs/design.md), [exception conventions](exception-table-types.md).

The selected local proof plus a single-instruction KOperation preserves word progress, byte addresses and source flags at greater compiler/descriptor effort. It refuses unproved counts and still needs the aggregate-return lowering before the real Linux body emits. The family checks do not prove every fault path, and no runtime speed or whole-image gain was measured. Extending caller-context specialization would require accounting for every helper entry and its actual compiled contract. [Report and measured limits](../../experiments/p-asm-files/BATCH.md).

## Decision and rule location

The C++ [MC lifter](../../tools/componentizer/plan/asm_function_lifter.h) owns count-to-byte proof and register progress; [fault_rep_data.h](../../tools/componentizer/plan/fault_rep_data.h) describes the instruction and configured exception types. [Design Compilation and KOperations](../../docs/design.md) owns faithful machine lowering; [implementation.md](../../docs/implementation.md) requires a containing WK result before crediting a generic rule. The stock verifier and its budgets are unchanged. [Actual image and remaining ABI failure](../../experiments/p-asm-files/rep-words-20261010.csv).

## Notice it early

Name the units of every extent, remaining count and pointer increment. Test `UINT64_MAX / element_size` and the first overflowing count, an unbounded formal and a locally shifted formal. Inspect the helper after SSA/optimization rather than borrowing an earlier caller range. Keep null/both-range negatives, actual fault coverage and the real source's next codegen failure separate from successful family comparisons. [Retained controls](../../tools/componentizer/plan/test_asm_fault_rep.py), [results](../../experiments/p-asm-files/rep-words-20261010.csv).

## Related lessons

[Exception types](exception-table-types.md), [record-stride wrap](record-stride-wrap.md), [shared callee entry facts](shared-callee-entry-facts.md), [BPF call ABI](bpf-call-abi.md).

## Word/tail result transport, 2026-10-11

The [register-equation rule and CSVs](../../experiments/p-asm-files/register-alignment-20261011.md)
remove the actual `rep_movs_alternative` aggregate-return barrier: both pointers
follow input base + input byte count - returned byte count, including recovery.
The 146-instruction body still stops before verification at an unsized prototype.
Returning a scalar count does not supply a verifier range for a fault operation's
result. A protected-copy family rejects on unbounded pointer arithmetic, even
when its C driver checks the count: LLVM puts the reconstructed GEP before that
check. A plain REP loop also rejects its pointer bound; enlarging the fixture
buffer moves the offending offset rather than repairing the induction. Those
KVM rejections remain in `results/p-register-alignment-20261011.tar.gz`.
The final straight-line word-step family admits and matches 1,024 pairs, but
establishes arithmetic transport only, with no fault or REP-loop admission.
Its finite sequence belongs to test source and is not a product loop cap.
