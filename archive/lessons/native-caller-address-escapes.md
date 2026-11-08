# LLVM users did not include every native use of a function address

Proving an assembly callee's incoming register bits from its direct callers is unsafe when another native path can obtain that function's address. LLVM users alone do not enumerate addresses installed by file assembly or retained in linked data.

## What happened

On 2026-10-10 [133e258d](https://github.com/eunomia-bpf/ebpfos/commit/133e258d) extended native register facts through ordinary C tail wrappers. Three host controls initially exposed missed address uses: assembly data pointers, RIP-relative LEA and absolute immediates. The correction retains unknown entry bits for all three. [Batch analysis](../../experiments/p-asm-files/BATCH.md) and [CSV](../../experiments/p-asm-files/c-abi-20261010.csv) cite `results/p-c-abi-20261010.tar.gz`, including `native-escapes-before.log` and final host controls. Eleven host tests pass; a separate representative family has 1,024 native/BPF KVM pairs with zero differences and canonical stock admission. Those pairs do not execute the excluded escape cases or establish an original-kernel admission gain.

## Root cause

Native entry analysis had to cover linked image uses in addition to IR calls. [The implementation diff](https://github.com/eunomia-bpf/ebpfos/commit/133e258d) checks linked allocated non-executable bytes and decoded address-producing instructions; it combines that with compatible C calls and the actual removal of discard-addressability markers. A source i32 declaration cannot supply missing physical upper bits. The three failed host controls establish these omissions, not completeness for every architecture or future encoding.

## Options and trade-offs

Trusting only LLVM users costs little but can manufacture register facts for an unobserved incoming path. Giving every escaped entry unknown bits is conservative and can reduce compilation coverage. Scanning the linked image and native transfers adds analysis effort; conservative byte matches may also exclude harmless address-like data. Proving all indirect producers would need stronger value-flow closure. The chosen exclusion preserves Linux's actual register contents and introduces no runtime overhead or stock-verifier relaxation. It fits [Design P2–P4 Compilation](../../docs/design.md); performance and full-image gains remain unmeasured.

## Decision and rule location

[NativeCallerRegisters](../../tools/componentizer/plan/asm_caller_registers.h) owns native escape/index discovery; [NativeCEntryRegisters](../../tools/componentizer/plan/asm_file_batch.h) combines it with IR uses and caller facts. Escapes retain unknown state. [Design Compilation](../../docs/design.md) owns complete machine semantics rather than trusting declared narrow types.

## Notice it early

Include assembly-installed data pointers and address materialization in negative controls. Inspect original executable/data sections and every incoming transfer before propagating a register fact through C wrappers. Confirm that discard markers actually disappeared from the linked image.

## Related lessons

[Narrow asm inputs](narrow-asm-input-upper-register-bits.md), [inline alternative input facts](inline-alternative-input-facts.md), [indirect callx](indirect-callx.md).

## Supplied IR address uses and callback returns, 2026-10-26

The [U callback-return repair/CSVs](../archive/experiments/u-imports/callback-returns-20261026/analysis.md)
finds a related omission in the source-effects checker: following operands
from the selected body missed its address in a global ops initializer and
another function's registration. Both synthetic return changes were allowed
with zero affected effects. The shared checker now scans the function's IR
uses; only a direct callee operand is known not to expose its address.
The host preflight shares this decision. Ninety-three host controls pass,
and fresh identical-source gates retain all 5,172 frozen names. Across the
103 saved source pairs, checkability remains 23 while allowances fall from
six to three. The third withdrawn allowance has only a discard-addressability
marker: this is a recorded conservative refusal, not evidence of runtime
publication. Raw: `results/u-callback-returns-20261026/`. This scan covers the
supplied IR only; it does not discharge this lesson's separate native-image
and external-use obligations, or establish general semantic equivalence.

The later [module-assembly callback repair/CSVs](../archive/experiments/u-imports/asm-callback-20261026/analysis.md)
reproduces the same omission through assembly data and alias references, which
create no ordinary LLVM use edge. Reuse the compiler's MC module-symbol reader
and compare the function's exact mangled spelling against references and
bindings. The reference-only prototype still missed a weak alias; its retained
counterexample requires the binding records too. Unknown source targets and
parse failures conservatively retain callback return effects. All 101 final
host controls and 5,172 frozen identical-source gates pass. The final 103-pair
replay retains every prior source decision: 23 checkable and three allowed.
Raw: `results/u-asm-callback-20261026/`. Module assembly coverage still does not
establish complete native-image or instruction-inline-assembly address use.

## Shared table entry ownership, 2026-10-27

The [RT caller-ownership analysis and CSVs](../archive/experiments/rt-linking/owned-callers-20261027/analysis.md)
reproduces the same gap for immutable operations tables. An IR-only caller
closure accepts f when its table sibling g calls f, even when outside inline
assembly calls g. Decoded native transfers expose that outside caller.
A later counterexample instead returns g's address with RIP-relative LEA or
an absolute immediate, creating neither an LLVM use nor a direct call.
The final native reader refuses those materializations too. All new direct-call
allowances require closed incoming source and native callers; external roots,
other tables, escaped helpers and unknown native contexts cannot justify them.
The KVM tmpfs workload exercises both a table call to shmem_unlink and the
existing shmem_rename2 direct call into it, with complete unchanged Linux
source versions. This is scoped native binding evidence, not a register-fact,
memory-safety or general concurrent-switching proof. Retained pre-correction
reader code and output remain raw; the final decision replay records any
changed rows separately from execution.
