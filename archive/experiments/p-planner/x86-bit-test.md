# Memory bit-test instruction lifting (2026-10-05)

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The C++ lifter binds memory and index operands through LLVM's constraint
parser, expands operand references, and records instructions from LLVM's X86
MC assembler parser. BT32mr, BT32mi8, BT64mr and BT64mi8 now lower to a load,
shift and carry result. The exact-template `bit_test` read rule is removed;
atomic BTS/BTR updates retain their existing lowering.

Register indices address a signed bit-string offset, including preceding
words. Immediate indices mask to the low five/six bits in the same word.
Opcode width controls operand truncation and the load. Loads allow unaligned
addresses, preserve asm volatility, and preserve compiler memory clobbers.
Only the defined carry output is accepted. Extra instructions, raw byte/value
emissions, section switches and segmented operands remain untouched.

The ready table's sole legacy read form, including its whitespace,
constraints, byte result and sideeffect flag, remains a native fixture.
Eight fixtures perform **800,000 native original-asm versus lifted-IR
comparisons**, covering all four opcodes, negative offsets, unaligned loads,
immediate masking, register-width modifiers and literal indices. Eight
negative fixtures cover unsupported flags, segments, instruction bundles,
metadata/data directives and noncanonical flag result types. LLVM verification,
BPF emission and the frozen producer with an empty template table pass.
An attempted wider flag-result fixture fails in LLVM's native backend with
`Glue output operand is of invalid type`; that diagnostic is retained and
those forms are rejected.

The measurement starts from P's `6032268b` iterator-range replay of R's
completed dd9ff round: **1,009 cut roots**, same image, final native identities
and producer recipe. Only the lifter changes; the proven numeric-iterator
range fix remains enabled. LLVM/Clang **18.1.3**, frozen compiler **eb543980**,
kernel source **dd9ff6c42**, guest image SHA-256
`5fada650ffdca2a0f11a007312e7f18c3365212126284178140e33560daca2c8`.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/r-unified-array-20261005.tar.gz](../../results/r-unified-array-20261005.tar.gz), [results/p-loop-next-20261005.tar.gz](../../results/p-loop-next-20261005.tar.gz).

[Full technical record and rounds](../../history/2026-10-10-p-planner-rounds.md#x86-bit-test).
