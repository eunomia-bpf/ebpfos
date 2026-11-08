# CPU state effects were counted as source-storage writes

An instruction can change architectural state or output registers without writing the source objects used to store callbacks. Carrying LLVM MC's conservative unmodeled-side-effect marker directly into that source write set loses precision; declaring every privileged instruction memory-free would instead erase real accesses. The [CPU-effect comparison](../archive/experiments/sc-static-calls/cpu-read-effects.md) records this analysis boundary.

## What happened

On 2026-10-10, [1dc0f483](https://github.com/eunomia-bpf/ebpfos/commit/1dc0f48360f070885455e7f37774fb739d0b451a) classified MC `MOV64rc` as a control-register read into a general register and `LIDT64m`/`LGDT64m` as descriptor reads. The paired canonical C++ query removes two false writer summaries at `setup_arch` instructions 12/111. All 93 other assembly summaries and all 95 source calls, attributes and ordering remain unchanged. The descriptor operations keep reads, including the separate [future-table-read obligation](descriptor-operand-versus-later-cpu-reads.md). [Eight-row CSV](../archive/experiments/sc-static-calls/cpu-read-effects-20261010.csv).

Sixteen new host controls cover read/write direction, literal instruction decoding, neighboring stores and changed address registers. Existing product controls lower ten sites and LLVM verification passes. LLVM 18.1.3 reads canonical IR/BTF in place; no discovery pass, whole-image compilation/verifier batch or KVM differential was run. Other writers keep APIC/clock target sets open, and no immediate admission gain is predicted. Raw `results/sc-cpu-read-effects-20261010.tar.gz` retains paired flow rows, sources, controls and patch. [Actual analysis and scope](../archive/experiments/sc-static-calls/cpu-read-effects.md).

The later report has a separate lesson for [descriptor destination spans](descriptor-store-complete-destination-span.md), retaining actual writes rather than treating reversed SIDT/SGDT operations as addressless. Its host preparation failures have their own [ElementType construction](llvm-elementtype-attribute-construction.md) and [mixed auto declaration](mixed-auto-declarator-types.md) records. The recurring snapshot-include failure remains within the [compiler stage environment lesson](scoped-compiler-stage-environment.md).

The [October 11 translation-state repair and CSV](../archive/experiments/sc-static-calls/TRANSLATION-EFFECTS-20261011.md)
extends this same boundary to MC `MOV64cr`, `INVLPG` and `INVPCID64`.
Five false writers disappear in three actual source bodies, two in CORE;
all 23 inspected assembly calls and six printed bodies remain unchanged.
Control-register assignments and INVLPG retain opaque CPU reads. INVPCID
also retains its complete 16-byte descriptor read, matching the two-word
descriptor in pinned `arch/x86/include/asm/invpcid.h`. Adjacent stores and
changed address registers remain visible. Raw
`results/sc-translation-effects-20261011.tar.gz` retains paired scoped queries
and the existing compiler controls. Unread source effects and other writers
keep APIC/clock open; no KVM, admission gain or whole-image run is claimed.
The first INVPCID candidate used the architectural mnemonic as its MC name.
The descriptor control failed and the source comparison retained that fifth
writer. LLVM 18's `llvm-mc --show-inst` names it `INVPCID64`; the corrected
rule uses that decoded identity. Failed controls, query rows and opcode
output remain under `failed-invpcid-name/` in the same raw archive.

## Root cause

The fallback conflated unmodeled machine state with possible source-storage writes. Decoding the actual operand direction supports a narrower write summary while preserving register changes for later address attribution. A control-register result used by a following store still produces an unknown write; suppressing that subsequent store is not part of the repair. [C++ patch and discriminating controls](https://github.com/eunomia-bpf/ebpfos/commit/1dc0f48360f070885455e7f37774fb739d0b451a).

## Options and trade-offs

Keeping every unknown write is conservative and cheap but hides known source dependencies. Treating all privileged instructions as addressless is also cheap but loses descriptor reads, stores and changes of memory interpretation. A `setup_arch` exception would avoid generic analysis without explaining other instruction streams. [Paired source comparison](../archive/experiments/sc-static-calls/cpu-read-effects.md), [design P1/P2/P4](../../docs/design.md).

The selected per-opcode MC classification costs compiler/control effort and narrows only the proven source-storage effect. It preserves Linux instructions, ordering and attributes and changes no verifier semantics or budget. Changed registers, adjacent accesses, reversed directions and unknown operations stay visible. No runtime cost, stock gain or closed target set was measured; faithful machine execution and remaining source producers are separate obligations. [Implemented controls](../../tools/componentizer/indirect_calls/test_asm_memory_effects.cpp), [measured limits](../archive/experiments/sc-static-calls/cpu-read-effects-20261010.csv).

## Decision and rule location

[asm_control_effects.h](../../tools/componentizer/indirect_calls/asm_control_effects.h) and [asm_memory_effects.h](../../tools/componentizer/indirect_calls/asm_memory_effects.h) own decoded analysis effects. [Design function-pointer calls and Verification](../../docs/design.md) still requires complete producers and verified targets. This is no machine-operation admission contract, pointer authority or revival of native callback substitution. [SC report](../archive/experiments/sc-static-calls/cpu-read-effects.md).

## Notice it early

Name which state an effect describes: registers, CPU state or addressable source objects. Decode the complete stream and test reads beside reversed writes and stores through overwritten registers. Compare unchanged call attributes and remaining writer summaries, then retain pending WK/KVM status rather than turning two clearer summaries into admissions. [Actual control patch](https://github.com/eunomia-bpf/ebpfos/commit/1dc0f48360f070885455e7f37774fb739d0b451a).

## Related lessons

[Scalar port effects](scalar-port-callback-effects.md), [future descriptor reads](descriptor-operand-versus-later-cpu-reads.md), [descriptor writes](descriptor-store-complete-destination-span.md), [LLVM memory domains](inaccessible-effects-versus-source-writes.md), [assembly write census](assembly-write-destination-census.md).

## Native imports discarded the effect proof, 2026-10-13

The [native callback-effect check/CSV](../archive/experiments/sc-static-calls/NATIVE-CALLBACK-EFFECTS-20261013.md)
finds the same false writer after importing the original operation as a kfunc.
The declaration loses its body, so IRQ enable/disable and CR4 reads become
opaque callback-storage writers. NativeSet now proves the complete retained
body's effects and carries that fact to callback analysis, preserving LLVM
attributes, ordering and the actual call. Loads, stores, atomics, unknown
callees/assembly, temporary-stack effects and missing bodies stay conservative.

22 effect/refusal controls pass; the existing shared callback controls close
ten fields after three imported false writers disappear, with identical
LLVM instructions/attributes. 834 saved image call sites are a projection,
not a measured whole-image difference. Other source writers keep the five
CORE hubs open. The declaration-metadata control initially places attachments
after the signature; LLVM requires them before its return type. A copied
scalar driver first lacks execute mode, then rejects the nonleaf callback
unit. Both failures remain in `results/sc-native-callback-effects-20261013/`;
no KVM differential or original admission is claimed, and no stand-in callee
is supplied. WK alone measures the next full run.

## Unannotated local branches, 2026-10-14

The [SC group check/CSV](../archive/experiments/sc-static-calls/LOCAL-CONTROL-EFFECTS-20261014.md) finds a false writer in `delay_loop`: the complete-object checker demanded a Linux annotation record or asm-goto exit before considering ordinary local branches. The generic rule now checks their decoded instructions, relocations and destinations too, retaining stack/layout and actual-write refusals. All 1,736 requested writer bodies are available; 10,335 assembly calls yield one new no-memory summary and no lost summaries. Operands and ordering attributes stay identical. The MC suite passes; other source writers keep target sets open, so no admission or differential execution is claimed. Raw: `results/sc-local-control-effects-20261014/evidence.tar.gz`.

## A backend move descriptor remained a motion barrier, 2026-10-16

The [scheduler separated-word prototype](../experiments/proto/archive/performance/sched-separated-word-moves/analysis.md)
finds a related distinction in LLVM 18's BPF machine descriptions, rather than
x86 MC storage analysis. A control expected a noninterfering `MOV_rr` to be
crossed; its target descriptor has unmodeled side effects, so the new pass
correctly refuses it. The expectation is corrected and that barrier remains.
A separate generic COPY and explicitly described independent instructions
supply the positive controls. All 34 paired machine checks pass, including
partial-register reads/writes, calls and assembly barriers. No blanket
memory-free classification, source-storage permission or verifier relaxation
follows from a move-looking mnemonic. Raw:
`results/proto-sched-separated-word-moves-20261016-01/`.
