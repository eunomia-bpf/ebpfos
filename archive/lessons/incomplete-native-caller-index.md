# One undecoded native extent blocked a complete incoming-register proof

An analysis that derives entry-register facts from every native caller cannot treat an undecoded executable extent as though it contained no calls. Local success on a representative wrapper is insufficient when the whole linked caller index is incomplete.

## What happened

On 2026-10-10 [133e258d](https://github.com/eunomia-bpf/ebpfos/commit/133e258d) propagated proved register definitions through ordinary C tail wrappers. LLVM 18.1.3 could not decode the actual LKGS encoding at `load_gs_index+10`, leaving the native incoming index incomplete. The full RDX input of `copy_mc_enhanced_fast_string` remained unbound, affecting 8,643 closure reaches without establishing 8,643 potential gains. The all-120 MC result remained 34 definitions, 47 aliases and 39 unavailable; the overlay was byte-identical to the preceding MC run. [Batch analysis](../../experiments/p-asm-files/BATCH.md) and [CSV](../../experiments/p-asm-files/c-abi-20261010.csv) cite `results/p-c-abi-20261010.tar.gz`, including `all-120-mc-final.log`, `lkgs-native.log` and `lkgs-parser.log`. A separate family matched 1,024 native/BPF KVM pairs and admitted on canonical stock Linux; no original-kernel admission gain was measured.

## Root cause

A subsequent [MC-index probe](../../experiments/p-asm-files/BATCH.md) and
[CSV](../../experiments/p-asm-files/mc-index-20261010.csv), raw
`results/p-mc-index-20261010.tar.gz`, used LLVM 20.1.2 in an isolated MC helper.
It decoded nine LKGS sites and completed the index; unknown opcodes still
supplied no register-transfer semantics. `proof-detail.json` then showed no
incoming direct caller for `copy_mc_to_kernel`: its entry RDX remained unknown.
Three other formal-register facts improved, but the all-120 overlay stayed
byte-identical at 35 definitions/47 aliases/38 unavailable plus one variant.
The candidate was withdrawn. Index completeness is necessary, not sufficient:
an unobserved entry does not establish a register value. No KVM run or original
admission gain was claimed. The separate
[compiler API lesson](newer-mc-decoder-does-not-port-compiler-apis.md)
retains the failed combined build and the isolated helper's limited support.

The compiler needed a complete incoming-transfer set to intersect register facts, while its actual decoder did not accept one executable extent. [NativeCallerRegisters](../../tools/componentizer/plan/asm_caller_registers.h) marks that index invalid; [NativeCEntryRegisters](../../tools/componentizer/plan/asm_file_batch.h) refuses entry facts from it. Inference: stopping the proof prevents unknown code from being silently treated as a non-caller. The initial evidence establishes the LLVM 18 decoder gap; the later probe establishes LLVM 20 decoding only for the recorded sites, not every LKGS encoding.

## Options and trade-offs

Ignoring failed extents improves apparent coverage but invents a complete caller proof. Using a narrow C parameter as a substitute can change Linux's full physical register contents. Retaining unknown facts is faithful, low effort and has no runtime cost, but blocks compilation progress. Supporting the actual encoding through LLVM MC, or proving an undecoded extent cannot reach the entry by another sound analysis, costs compiler work and needs real source controls. It fits [Design P2–P4 Compilation](../../docs/design.md); decoder repair cannot grant pointer authority, relax stock limits or replace measured admission. No performance effect was measured.

## Decision and rule location

The native caller analysis above owns its completeness state; incomplete indexing supplies no incoming-register facts. [Design Compilation](../../docs/design.md) owns machine semantics. [Implementation Headline](../../docs/implementation.md) keeps the unchanged MC census and representative family separate from WK's image result.

## Notice it early

Decode every executable extent required by the proof and retain the first actual failure, exact bytes and LLVM identity. Compare known-caller intersections only after completeness is established. Treat overlapping closure reach as prioritization, not an admission count.

## Related lessons

[Native address escapes](native-caller-address-escapes.md), [narrow asm inputs](narrow-asm-input-upper-register-bits.md), [opcode operand coverage](fixed-register-operand-coverage.md), [zero-gain probes](zero-gain-probes.md), [wrong linker-map input](probe-used-nonexistent-linker-map.md), [report key mismatch](mc-index-extract-used-wrong-function-key.md).

## Recurrence: symbolic callers outside LLVM uses (2026-10-12)

The [SC repair and CSV](../archive/experiments/sc-static-calls/ASSEMBLY-CALLER-EFFECTS-20261012.md), raw `results/sc-assembly-callers-20261012T020615Z/`, records native assembly passing `unrelated_target` to private `callback_invoke`. The prior compiler encoded only its two LLVM caller producers. Incoming closure now retains unindexed native callers and code-address exposure, including assembler aliases. Known targets survive; no image admission is claimed.

A first draft conflated unavailable memory footprints with incoming calls and failed the data-only object controls. A later draft mistook compiler-emitted KOperation call bytes for native callers and failed the callback-value control. The final rule separates MC no-entry proof from memory effects and uses the existing compiler-owned KOperation marker contract, which validates metadata shape and ID rather than independently validating instruction bytes. Those exemptions do not clear memory obligations. Strict symbol refusal also rejected source data globals rendered as immediate operands; exact per-call constraint bindings preserve that case. Entry proofs cannot be cached by expanded spelling alone because identical synthetic symbols can bind different values.

## Shared table caller inventory, 2026-10-27

The [RT ownership trials and CSVs](../archive/experiments/rt-linking/owned-callers-20261027/analysis.md)
find LKGS undecoded by LLVM 18.1.3 in five native functions. The strict MC
trial admits no new rows. Stock GNU objdump 2.42 decodes this image, but its
displayed nearest symbol is not necessarily the owner: resolve actual numeric
ELF function extents, then map replacement blocks through existing Linux
alternative records. Treating every remaining auxiliary block as contradictory
loses forty existing eligible rows. The final reader distinguishes a definite
outside caller from unresolved auxiliary ownership. Unresolved text cannot
justify a new direct-call allowance; it retains the older IR-only eligibility
for an already eligible row unless native evidence contradicts that decision.
This deliberately does not claim a complete native ownership proof for every
retained legacy row. The superseded trials, their losses and later native
address-escape counterexample remain recorded beside the final whole-image
counts. No instruction semantics or verifier analysis changes.
