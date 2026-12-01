# A word byte-swap rotate changes live carry

A word rotation can give the correct swapped integer while changing a later carry consumer. Instruction lifting must preserve live flags and complete register state alongside value and fault behavior. [Executed comparison](../../experiments/proto/archive/native-abi/word-byte-swap-carry/analysis.md).

## What happened

On 2026-10-10 [8c68f3dbb](https://github.com/eunomia-bpf/ebpfos/commit/8c68f3dbb) published
the [word byte-swap prototype](../../experiments/proto/archive/native-abi/word-byte-swap-carry/analysis.md), which
compares MOVBE memory→AX, MOV/ROR AX,8 and MOV/XCHG AL,AH in a real
four-vCPU KVM Linux guest. All 96 three-control comparisons have equal
complete register values, but rotate changes CF in 16 of 32 mapped cases.
Actual following ADC receivers differ by one in those same cases. Exchange
matches native flags and consumers. Every failed load skips conversion;
all 192 fault paths retain the original full register and flags.

Eight source words, two incoming flag sets, task/hard-timer contexts and mapped/guard/crossing operands give 96 three-control comparisons. There are 288 actual operations/ADC consumers and 144 hard timers. For source `0x1234`, every successful sequence yields AX `0x3412`; with incoming CF set, MOVBE/exchange increment the receiver but rotate does not. The guest/tool identities are Linux #63, GCC 13.3.0, GNU ld 2.42 and QEMU 8.2.2 on AMD EPYC 7R12. [Complete setup and observations](../../experiments/proto/archive/native-abi/word-byte-swap-carry/analysis.md).

## Root cause

A 16-bit swap is not a defined BSWAP operation. Its
[primary reference](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2a-manual.pdf#page=214)
suggests byte exchange. A word rotate produces the same integer, but
[changes carry](https://cdrdv2-public.intel.com/868141/253667-089-sdm-vol-2b.pdf#page=535)
and leaves OF undefined for count eight. The prototype records 16 OF
changes without asserting any value for that undefined flag. A compiler
must preserve live source flags when replacing an instruction; a matching
integer and matching fault status are insufficient. AL/AH exchange was
measured in RAX only and requires a suitable legacy byte-register pair.
It is a register exchange, not an atomic memory operation.

The measured rotate sets CF from source bit 7 regardless of incoming CF. Six receivers become one larger and ten one smaller. OF at count eight is undefined: recording its 16 observed changes does not authorize requiring those values. Full destination equality in all 96 comparisons and retained upper 48 bits in all 288 calls therefore do not establish flag equivalence. [Defined-flag and receiver checks](../../experiments/proto/archive/native-abi/word-byte-swap-carry/analysis.md).

## Options and trade-offs

A rotate is a compact value computation but cannot replace a flag-preserving source operation when carry stays live. Exchanging AL/AH preserves the measured flags but constrains register allocation to a usable legacy byte pair; arbitrary allocation was not tested. Explicit byte extraction/combination with separately preserved flag state is another inferred compiler option with instruction/register cost. The compiler may discard a flag only after proving it dead in the actual source continuation. This retains [Design P1/P4](../../docs/design.md) and does not change stock semantics; the eventual BPF representation needs independent verification. Instrumented native timings include clocks, dispatch, capture, fault tracing and fixed order, so they select no cheapest compiled sequence. [Scope and time limits](../../experiments/proto/archive/native-abi/word-byte-swap-carry/analysis.md).

## Decision and rule location

The [293-row CSV](../../experiments/proto/archive/native-abi/word-byte-swap-carry/measurements.csv)
extracts `results/px3-word-byte-swap-carry-20261010-01/`, including its boot
clock-watchdog notice. Compressed raw is retained. All independently checked
values, defined flags, consumers, fault records, page contents and contexts
pass across 288 calls / 144 hard timers. This is native AMD execution;
no BPF compilation/admission, compiled replacement or other processor was
measured. Timing outlier causes remain untraced.

The producer retains exchange as a passing native control and rotate as a deliberate defined-carry mismatch. [Design Compilation/P4](../../docs/design.md) owns faithful lifting; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns execution limits. No MC lowering, BPF admission, whole-image gain or memory-atomic exchange is claimed. [Recovered analysis](../history/data/px3-word-byte-swap-carry-20261010-01.md).

## Notice it early

Follow the replacement with a real flag consumer, vary incoming CF independently from source bit 7, and inspect the entire destination register. Separate defined flags from undefined outputs and test faults with success-only conversion. Keep the boot watchdog notice and all timing outliers visible. [Actual controls and CSV](../../experiments/proto/archive/native-abi/word-byte-swap-carry/analysis.md).

## Related lessons

[Fault-path byte conversion](byte-conversion-must-follow-successful-faulting-load.md), [full-turn rotations](full-turn-rotate-is-not-flag-noop.md), [carry folding](carry-folding-loses-arithmetic-flags.md), [partial flag saves](lahf-sahf-saves-five-flags-and-clobbers-ah.md).
