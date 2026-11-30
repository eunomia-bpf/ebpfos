# LAHF/SAHF serialize five flags and write the accumulator's high byte

A partial flags representation loses overflow history across arithmetic and uses a real register field as storage. Substituting it for a full flags save/restore can therefore change both a following overflow consumer and the accumulator.

## What happened

On 2026-10-10 [4874de044](https://github.com/eunomia-bpf/ebpfos/commit/4874de044d9fef8702a358776ddbf731a7609f0d) published the GCC 13.3.0 native control on Linux `b809cfaaf37b` #63, QEMU 8.2.2 and AMD EPYC 7R12 KVM.

The [native flags round-trip control](../../experiments/proto/archive/native-abi/lahf-sahf-overflow-roundtrip/analysis.md)
compares LAHF/SAHF with a full PUSHFQ/POPFQ round trip around XOR AL,AL,
then executes SETO. Four-vCPU KVM completes 512 comparisons over all 64
CF/PF/AF/ZF/SF/OF combinations and four accumulator patterns, including
256 hard timer interrupts. Every predicted value, restored flag, consumer
and context check passes.

## Root cause

The partial save records SF/ZF/AF/PF/CF, with fixed reserved bits. Only
32 distinct bytes represent the 64 six-flag states. Once XOR clears OF,
SAHF leaves that current OF unchanged rather than recovering its old value.
The partial/full SETO results differ in all 256 comparisons with initially
set OF. There are 256 opposite-OF pairs with identical partial saves;
no decoding of that saved byte can recover which OF state produced it.
The observed representation agrees with the [LAHF reference](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2a-manual.pdf#page=616)
and [SAHF's five-flag write set](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2b-manual.pdf#page=582).

Saving the byte also changes AH. In all 512 tested patterns, the partial
control replaces the original AH with the packed flags; the full control
retains AH. Both zero AL because of the shared intervening XOR, and both
preserve bits above the low word. A flags-save substitution therefore needs
to account for both flag contents and the register it uses.

Another 256 paired task/timer observations have identical partial saves
but full saved words differing exactly in IF. Neither sequence changes IF
in this setup, and restoring a changed IF was not tested. The observed
byte cannot identify or reconstruct the original interrupt-enable state.
A compiler or machine-operation interface must distinguish that partial
arithmetic state from a full saved flags word.

Evidence: `results/px3-lahf-sahf-overflow-roundtrip-20261010-01/`, analyzed
in the prototype README with an [adjacent CSV](../../experiments/proto/archive/native-abi/lahf-sahf-overflow-roundtrip/measurements.csv).
Original build, module/disassembly, archive and audit remain compressed.
CPU, IRQ, page-fault and before/after context checks pass in both contexts.
This is native AMD EPYC 7R12 execution, with no BPF admission or compiled
replacement. Other processors and arbitrary privileged flag restoration
remain unmeasured. No product code or canonical image changed.

## Options and trade-offs

Using one saved byte is small but cannot encode the observed live OF or distinguish IF contexts. Preserving additional live state separately costs compiler values and register/storage work; preserving AH also needs its original field or an exactly modeled clobber. Full save/restore preserves more bits in this control but arbitrary privileged restoration is not tested and cannot be inferred safe. A compiler may omit dead flags only when source use analysis establishes that fact. These are semantic choices under [Design P4/P7 and KOperations](../../docs/design.md); any lowered representation still needs stock checks and actual differential execution. No BPF cost, instruction-cycle ranking or acceptance result is measured by these native instrumented intervals.

## Decision and rule location

[Design P4/P7](../../docs/design.md) owns source machine-state and execution-context fidelity. The [prototype analysis](../../experiments/proto/archive/native-abi/lahf-sahf-overflow-roundtrip/analysis.md) retains partial contents, AH writes, live SETO and untested privileged/other-processor cases. This observation implements no product flags-save substitution or verifier extension.

## Notice it early

Vary OF independently of the five saved bits, seed a distinguishable AH and execute a live flag consumer after intervening arithmetic. Compare complete registers and context flags, rather than the packed byte alone. Preserve the distinction between SAHF leaving OF unchanged and earlier arithmetic clearing it.

## Related lessons

[Flag write masks](adx-carry-bits-have-independent-write-masks.md), [NEG's live carry](negation-expansion-complements-carry-flags.md), [interrupt saved-frame state](interrupt-direction-flag-versus-saved-frame.md), [aliased XADD outputs](xadd-sum-write-wins-over-old-value-output.md).
