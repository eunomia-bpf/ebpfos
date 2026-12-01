# Byte conversion must follow a successful faulting load

A successful byte-swapped value does not establish a correct expansion of a faulting load. If the original instruction's exception continuation retains its old destination, running conversion after a failed constituent load changes Linux's observed register state. [Native continuation report](../../experiments/proto/archive/native-abi/movbe-fault-conversion/analysis.md).

## What happened

On 2026-10-10 [42970a8e9](https://github.com/eunomia-bpf/ebpfos/commit/42970a8e9) published
the [MOVBE continuation prototype](../../experiments/proto/archive/native-abi/movbe-fault-conversion/analysis.md), which
measured 288 native operations in a four-vCPU KVM Linux guest, including
144 hard-timer calls and 192 page faults. Its
[CSV](../../experiments/proto/archive/native-abi/movbe-fault-conversion/measurements.csv) extracts
`results/px3-movbe-fault-conversion-20261010-01/`; compressed raw is retained.

A MOVBE load with an ordinary register-preserving exception-table fixup
retains the complete old destination when the source is unmapped, including
when the operand crosses from a mapped page into its guard. A MOV/BSWAP
expansion whose fault continuation still executes BSWAP changes that old
value in 40 of 64 fault comparisons. Sixteen 32-bit cases additionally clear
initially nonzero upper register bits. All status codes and flags agree,
and all mapped results agree. Skipping BSWAP on the failed-load path matches
native results in every tested input. Zero or palindromic old values can
hide the unwanted conversion.

The guest is Linux `7.1.8-00269-gb809cfaaf37b-dirty #63`, GCC 13.3.0, GNU ld 2.42 and QEMU 8.2.2 on AMD EPYC 7R12. CPU-1 task and pinned hard-timer controls use both 32/64-bit widths, mapped ends, guard starts and crossing operands. All 866 raw semantic records match the 292-row CSV. No BPF compiler/verifier/JIT runs. [Identity, disassembly and scope](../../experiments/proto/archive/native-abi/movbe-fault-conversion/analysis.md), [data review](../history/data/px3-movbe-fault-conversion-20261010-01.md).

## Root cause

The exception entry protects the load, but its continuation still reaches the extra conversion. That conversion acts on the old value, not a newly loaded result. Starting at `0xdecafbad12345678`, the failed unsafe 32-bit form returns `0x78563412`; the 64-bit form returns `0x78563412adfbcade`, while native/guarded forms retain the original. Equal status one and equal flags conceal these destination differences. This cause is observed in the retained sequences and results, rather than inferred from status alone. [Setup and comparisons](../../experiments/proto/archive/native-abi/movbe-fault-conversion/analysis.md).

## Options and trade-offs

Converting only after a successful load preserves the measured register-retaining fixup and successful arithmetic, at the cost of representing its control flow explicitly. Converting on every continuation is simpler but fails the measured Linux behavior; zero or palindromic old values merely hide it. A value/status KOperation may instead have a declared clearing or unused/unspecified failure value, but that is a different source contract and cannot replace a retaining fixup without justification. These latter interface options are inferred, not tested variants. Preserving exceptional edges fits [Design P1/P4 and Compilation](../../docs/design.md); stock admission still needs its own static proof, and a scalar status grants no pointer validity. Native instrumented medians include clocks, capture and fault tracing, so they price neither a BPF branch nor a product instruction.

## Decision and rule location

A compiler's expansion must preserve each exceptional continuation, not
just the instruction's successful arithmetic. A value/status KOperation
must specify what the value means on failure. Retaining or clearing a value
requires an appropriate fault path; an unspecified, unused failure value
has a different contract. Neither the status nor a returned scalar grants
pointer validity. This is a native fault-semantics result, not verifier
admission or a compiled replacement. The
[primary MOVBE reference](https://cdrdv2-public.intel.com/868141/253667-089-sdm-vol-2b.pdf#page=53)
documents conversion and page faults; retention was measured on this AMD
guest. Other processors, stores and the 16-bit form remain untested.

[Design P4](../../docs/design.md) owns source behavior and [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest KVM evidence. The producer publishes a semantic control, not a shipped replacement rule, whole-image gain or new verifier exception. Its guarded expansion matches every tested input, without proving other fixup classes or arbitrary hardware.

## Notice it early

Draw both successful and exceptional edges before expanding a protected instruction. Test asymmetric nonzero old values with nonzero upper halves, guard-start and crossing faults, and compare full destinations as well as flags/status. Preserve actual fault records and inspect emitted sequences so a matching successful result cannot hide execution of a failure-only conversion. [Executed controls](../../experiments/proto/archive/native-abi/movbe-fault-conversion/analysis.md).

## Related lessons

[Word swaps and live carry](word-byte-swap-rotate-changes-carry.md), [CMOV faults and upper bits](cmov-predicate-versus-source-and-upper-bits.md), [exception-table classes](exception-table-types.md), [fault status and stores](fault-status-store-effects.md).
