# Byte conversion must follow a successful faulting load

The [MOVBE continuation prototype](../../experiments/proto/movbe-fault-conversion/README.md)
measured 288 native operations in a four-vCPU KVM Linux guest, including
144 hard-timer calls and 192 page faults. Its
[CSV](../../experiments/proto/movbe-fault-conversion/measurements.csv) extracts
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
