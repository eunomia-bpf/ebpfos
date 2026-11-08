# A descriptor store needed its complete destination span

SIDT and SGDT change ordinary source storage even though their decoded descriptions also mention architectural state. Treating them as unknown callback writers obscures known data-only writes; treating them as addressless would erase a real ten-byte destination access. The whole span matters, including bytes beyond an ordinary machine word.

## What happened

On 2026-10-10, [2a267a67](https://github.com/eunomia-bpf/ebpfos/commit/2a267a6783395ab6723d92bdd43203af08ff0cf7) added the exact MC write classification and complete source-span controls. The [analysis](../archive/experiments/sc-static-calls/descriptor-write-effects.md) and [sixteen-row CSV](../archive/experiments/sc-static-calls/descriptor-write-effects-20261010.csv) record four changed writer summaries in `cpu_init_exception_handling`, `page_fault_oops` and `insn_get_seg_base`. All 67 other assembly summaries and all 71 source calls retain their effects/attributes. Six canonical functions were queried with LLVM 18.1.3; canonical IR/BTF were read in place.

Seven new MC controls and four source-span controls pass. A complete ten-byte data-only object excludes callback effects, while short objects, an overrun and a callback overlay keep their writes. Changed/indexed destinations, literal bodies and invalid LOCK forms remain unresolved; a neighboring store retains its separate span. Existing product verification lowers ten calls. Raw `results/sc-descriptor-write-effects-20261010.tar.gz` retains paired queries, source/control snapshots and failed initial builds. No discovery, full-image batch, stock admission or KVM differential ran; other writers keep APIC/clock bindings open and immediate gain is predicted zero. [Controls and scope](../archive/experiments/sc-static-calls/descriptor-write-effects.md).

## Root cause

The unknown-effect fallback did not combine decoded write direction/width with the existing storage graph. Knowing an opcode or one eight-byte field is insufficient: the full destination can cross the object or overlap callback storage. The implemented negative cases establish that refusal boundary; this is analysis precision, not an observed unsafe admission. [C++ change](https://github.com/eunomia-bpf/ebpfos/commit/2a267a6783395ab6723d92bdd43203af08ff0cf7).

## Options and trade-offs

Keeping the unknown writer is conservative but loses source attribution. Dropping the write because it involves CPU state, or checking only a word, is cheaper and loses the native storage effect. Exact per-instruction width plus complete data-only span analysis costs compiler/control effort and preserves Linux instructions, ordering and attributes. A source-function exemption would violate [Design P1/P2/P4](../../docs/design.md). The chosen analysis narrows callback effects without granting memory authority or changing stock verifier checks; faithful operation admission remains separate. No runtime cost, target-set closure or stock gain was measured.

## Decision and rule location

Decoded effects live in [asm_memory_effects.h](../../tools/componentizer/indirect_calls/asm_memory_effects.h); complete storage/refusal cases live in [test_object_types.cpp](../../tools/componentizer/static_calls/test_object_types.cpp). [Design function-pointer calls](../../docs/design.md) and the [function-pointer idiom](../history/idioms/function-pointer-calls.md) retain complete write/target obligations. The report leaves containing WK and differential evidence pending.

## Notice it early

Test the decoded width against a complete object, a short object, a crossing access and a callback overlay. Keep original writes and LLVM attributes visible while comparing callback summaries. Report unresolved effects separately from clearer data-only attribution.

## Related lessons

[CPU state versus source writes](cpu-state-effects-versus-source-storage-writes.md), [future descriptor reads](descriptor-operand-versus-later-cpu-reads.md), [operand versus whole-call effects](operand-footprint-not-call-effects.md), [ElementType construction](llvm-elementtype-attribute-construction.md).
