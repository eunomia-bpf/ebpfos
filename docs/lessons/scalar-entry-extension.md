# Native extension promises did not bound independent global inputs

A narrow source parameter may arrive at independent global verification as an unconstrained BPF scalar even when LLVM’s native calling convention promises a pre-extended value. Relying on that promise can erase the operation that implements the source integer width.

## What happened

On 2026-10-10 [2e0fe919](https://github.com/eunomia-bpf/ebpfos/commit/2e0fe919) traces WK `212020` failures in `inat_get_opcode_attribute` and `inat_get_last_prefix_id` to real `i8 zeroext` formals. LLVM 18 emitted a 32-bit copy instead of a byte mask. Removing extension attributes at independently checked global definitions after optimization caused `r1 &= 255`; the two real functions retained their source prototypes, tables and instruction counts (7/11). Static callers and extern interfaces retained their ABI. See [the idiom](../idioms/scalar-entry-extension.md) and `results/v-table-fields-20261010.tar.gz`.

The initial signed-address failure and revised value-only control are retained separately in [the signed-index lesson](signed-index-bounds-folding.md). Whole-image gains remain WK’s measurement; this lane reran none.

WK `wk-20261010T035509Z` exposed the next case: `inat_get_avx_attribute`
checked a byte-masked register but indexed its 1,024-byte table with a separately
masked copy. Stock verification rejected offset 8,160. Splitting Boolean
branches and widening the LLVM comparisons did not repair the generated
register relationship. Loading the existing argument buffer as `i64` and
truncating repeated the failure. Direct source-width loads from that buffer
retained the checked value: the real Linux body loaded independently in KVM
(65 emitted instructions, 66 processed), while the original 66-instruction
object still rejected. The generic control matched separate native Linux in
4,096 KVM pairs; host diagnostics checked three source widths and extracted
caller ABIs. [The short report and CSV](../../experiments/v-verifier/SCALAR-REGRESSION-20261010.md)
cite every trial under `results/v-guard-regression-20261010/`. Full-image delta
remains WK's measurement.

## Root cause

LLVM’s parameter extension promise assumed a conforming native caller, while stock independent global verification had no corresponding input bound.

## Options and trade-offs

Trusting the attribute is cheap but omits a necessary width operation at this boundary. Normalizing source-width inputs at independent definitions requires generic ABI care and leaves real source values unchanged; it must not invent an index bound or change static/extern caller conventions. Unnecessary masks can cost instructions, so the boundary rule matters. P2/P3/P4 require source integer fidelity and unchanged verifier reasoning; full-image admission and performance remain separate measurements.

## Decision and rule location

[The scalar-entry idiom](../idioms/scalar-entry-extension.md) owns the boundary normalization; [design Compilation/Verification](../design.md) owns generic source-faithful lowering and stock admission.

## Notice it early

Compare real formal width/attributes with emitted BPF at the independently verified entry, using upper-bit-set inputs and separate signed-value/address controls.

## Related lessons

[immutable table bounds](immutable-table-bounds.md), [bpf call abi](bpf-call-abi.md), [loop scalar range](loop-scalar-range.md).

The separate [Boolean host-result ABI lesson](boolean-ffi-result-width.md) records the 2026-10-10 ACPI control's mismatched `i1`/C Boolean interface. It does not change the independently checked global input-width rule.
