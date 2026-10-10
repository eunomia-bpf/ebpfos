# CPU state effects were counted as source-storage writes

An instruction can change architectural state or output registers without writing the source objects used to store callbacks. Carrying LLVM MC's conservative unmodeled-side-effect marker directly into that source write set loses precision; declaring every privileged instruction memory-free would instead erase real accesses. The [CPU-effect comparison](../../experiments/sc-static-calls/cpu-read-effects.md) records this analysis boundary.

## What happened

On 2026-10-10, [1dc0f483](https://github.com/eunomia-bpf/ebpfos/commit/1dc0f48360f070885455e7f37774fb739d0b451a) classified MC `MOV64rc` as a control-register read into a general register and `LIDT64m`/`LGDT64m` as descriptor reads. The paired canonical C++ query removes two false writer summaries at `setup_arch` instructions 12/111. All 93 other assembly summaries and all 95 source calls, attributes and ordering remain unchanged. The descriptor operations keep reads, including the separate [future-table-read obligation](descriptor-operand-versus-later-cpu-reads.md). [Eight-row CSV](../../experiments/sc-static-calls/cpu-read-effects-20261010.csv).

Sixteen new host controls cover read/write direction, literal instruction decoding, neighboring stores and changed address registers. Existing product controls lower ten sites and LLVM verification passes. LLVM 18.1.3 reads canonical IR/BTF in place; no discovery pass, whole-image compilation/verifier batch or KVM differential was run. Other writers keep APIC/clock target sets open, and no immediate admission gain is predicted. Raw `results/sc-cpu-read-effects-20261010.tar.gz` retains paired flow rows, sources, controls and patch. [Actual analysis and scope](../../experiments/sc-static-calls/cpu-read-effects.md).

The [descriptor-store follow-up and CSV](../../experiments/sc-static-calls/descriptor-write-effects.md)
retain the reversed SIDT/SGDT operations as complete 10-byte writes. Four
unclassified writers now resolve to data-only storage; 67 other source
summaries remain identical. Seven MC controls and four source-span cases keep
short objects, overruns and callback overlays unresolved. Raw:
`results/sc-descriptor-write-effects-20261010.tar.gz` (`flow-*.jsonl`,
`object-controls.log`, `checks.json`). This supplies no target-set closure or
admission credit. The source-span control requires LLVM 18's
`Attribute::get(context, Attribute::ElementType, type)` for its indirect asm
operand; the attempted `getWithElementType` method does not exist.
`object-control-build-first.log` retains that failed host preparation; the
corrected build and controls pass. An initially misresolved LLVM include in
the baseline snapshot is also retained, separately from the paired comparison.

## Root cause

The fallback conflated unmodeled machine state with possible source-storage writes. Decoding the actual operand direction supports a narrower write summary while preserving register changes for later address attribution. A control-register result used by a following store still produces an unknown write; suppressing that subsequent store is not part of the repair. [C++ patch and discriminating controls](https://github.com/eunomia-bpf/ebpfos/commit/1dc0f48360f070885455e7f37774fb739d0b451a).

## Options and trade-offs

Keeping every unknown write is conservative and cheap but hides known source dependencies. Treating all privileged instructions as addressless is also cheap but loses descriptor reads, stores and control-register writes. A `setup_arch` exception would avoid generic analysis without explaining other instruction streams. [Paired source comparison](../../experiments/sc-static-calls/cpu-read-effects.md), [design P1/P2/P4](../design.md).

The selected per-opcode MC classification costs compiler/control effort and narrows only the proven source-storage effect. It preserves Linux instructions, ordering and attributes and changes no verifier semantics or budget. Changed registers, adjacent accesses, reversed directions and unknown operations stay visible. No runtime cost, stock gain or closed target set was measured; faithful machine execution and remaining source producers are separate obligations. [Implemented controls](../../tools/componentizer/indirect_calls/test_asm_memory_effects.cpp), [measured limits](../../experiments/sc-static-calls/cpu-read-effects-20261010.csv).

## Decision and rule location

[asm_control_effects.h](../../tools/componentizer/indirect_calls/asm_control_effects.h) and [asm_memory_effects.h](../../tools/componentizer/indirect_calls/asm_memory_effects.h) own decoded analysis effects. [Design function-pointer calls and Verification](../design.md) still requires complete producers and verified targets. This is no machine-operation admission contract, pointer authority or revival of native callback substitution. [SC report](../../experiments/sc-static-calls/cpu-read-effects.md).

## Notice it early

Name which state an effect describes: registers, CPU state or addressable source objects. Decode the complete stream and test reads beside reversed writes and stores through overwritten registers. Compare unchanged call attributes and remaining writer summaries, then retain pending WK/KVM status rather than turning two clearer summaries into admissions. [Actual control patch](https://github.com/eunomia-bpf/ebpfos/commit/1dc0f48360f070885455e7f37774fb739d0b451a).

## Related lessons

[Scalar port effects](scalar-port-callback-effects.md), [future descriptor reads](descriptor-operand-versus-later-cpu-reads.md), [LLVM memory domains](inaccessible-effects-versus-source-writes.md), [assembly write census](assembly-write-destination-census.md).
