# LAHF/SAHF serialize five flags and write the accumulator's high byte

The [native flags round-trip control](../../experiments/proto/lahf-sahf-overflow-roundtrip/README.md)
compares LAHF/SAHF with a full PUSHFQ/POPFQ round trip around XOR AL,AL,
then executes SETO. Four-vCPU KVM completes 512 comparisons over all 64
CF/PF/AF/ZF/SF/OF combinations and four accumulator patterns, including
256 hard timer interrupts. Every predicted value, restored flag, consumer
and context check passes.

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
in the prototype README with an [adjacent CSV](../../experiments/proto/lahf-sahf-overflow-roundtrip/measurements.csv).
Original build, module/disassembly, archive and audit remain compressed.
CPU, IRQ, page-fault and before/after context checks pass in both contexts.
This is native AMD EPYC 7R12 execution, with no BPF admission or compiled
replacement. Other processors and arbitrary privileged flag restoration
remain unmeasured. No product code or canonical image changed.
