# Scalar IR for decoded SHA-256 instructions

The image's `sha256_ni_transform` is a plain computational assembly body.
Its missing instruction forms now lower through LLVM MC opcodes in the
existing vector register state, without replacing the function or recognizing
source text. Instruction definitions are from Intel's
[SHA extensions specification](https://www.intel.com/content/dam/develop/external/us/en/documents/intel-sha-extensions-white-paper-402097.pdf),
figures 4–5 and table 3, and its
[instruction reference](https://cdrdv2-public.intel.com/789581/325383-sdm-vol-2abcd.pdf),
the entries for SHA256MSG1, SHA256MSG2, SHA256RNDS2, PALIGNR, PUNPCKHQDQ and PADDD.

`SHA256MSG1rr` adds each old destination dword to the small-sigma-zero
calculation of its successor; the last successor is the source's lowest
dword. `SHA256MSG2rr` adds small-sigma-one terms from the source's upper
two dwords to the first two results, then uses those new results for the
last two. `SHA256RNDS2rr` reads the old destination's C,D,G,H, the explicit
source's A,B,E,F and the implicit XMM0 message terms. Two scalar rounds
produce its new A,B,E,F. Every addition wraps at 32 bits, without LLVM
overflow flags; rotates, shifts, choice and majority use integer operations.
Only register forms are implemented; memory forms remain separate opcodes.

`PUNPCKHQDQrr` interleaves the operands' upper qwords. `PALIGNRrri` takes
the low 16 bytes of the source/destination concatenation shifted right by
its decoded unsigned byte count; bytes beyond the 32-byte concatenation
are zero, including all counts of 32 or greater. `PADDDrm` adds the decoded
memory operand's four dwords independently. These rules read every operand
before writing overlapping registers. Legacy writes preserve upper YMM/ZMM
lanes and leave integer flags unchanged; the existing VEX rules still zero
upper lanes. No instruction here requires a KOperation.

The alignment check for aligned vector loads now runs after general register
state has been promoted to SSA. Otherwise a register containing a local
read-only ELF table address hides its alignment at emission time. Each scalar
load initially has alignment one. The lifter records its required alignment,
proves all surviving requirements with LLVM `getKnownAlignment` after SSA
simplification, then attaches the proved alignments. Missing facts still reject
the function. Newly added alignment metadata cannot be used to prove itself.
The original constant section's declared alignment or an existing typed
argument supplies the fact; no alignment is inferred from a function name.

The opcode diagnostic compares 267 assembled instruction fixtures against
their lifted native IR: 1,376 randomized/boundary input pairs, all 256 PALIGNR
immediates, overlapping operands, implicit XMM0 source/destination aliases,
upper-lane preservation and carry/zero flag consumers. Additional diagnostics
accept an explicitly aligned pointer, reject an unknown alignment, and reject
an unbound implicit message register. The existing twelve whole-function
lifter diagnostics pass too. These are bounded host diagnostics.

The first whole-body control lifts successfully and matches the original
assembly in 1,024 separate KVM LLVM-native comparisons, but default BPF code
generation exceeds its stock 512-byte stack budget:
`results/p-asm-sha-ni-pointer-20261007/`. LLVM source-order and hybrid schedules
generate code within that budget on this IR; the runner exposes the ordinary
`llc -pre-RA-sched` option. Scheduling changes value lifetimes and spill cost,
not instruction semantics, loop tests, memory authority or verifier limits.
Stock admission and separate native/eBPF execution are required independently.

The numerical review is a test-only implementation of the compression
equations in [NIST FIPS 180-4](https://nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.180-4.pdf),
sections 4.1.2, 4.2.2 and 6.2.2. It is checked against twelve complete hashes
with standard initialization and padding, including empty and multi-block
messages. It is never linked into the compiled program. Whole-body fixtures
use one or two full blocks and retain the complete state/guard and input
buffers; zero blocks and original kernel caller contexts remain unmeasured.

The completed private fixture is
`results/p-asm-sha-ni-exact-20261007/`: stock Linux 7.1.8 `#10` admission,
12,770 instructions processed at the unchanged 1,000,000 limit, and 1,024
separate original native/eBPF KVM comparisons with zero differences. The
generic [exact-loop-count rule](exact-loop-counts.md) exposes the original
pointer loop's proved iteration count to the verifier. Full state guards and
source bytes agree with the independent review. Original kernel callers and
their execution contexts are separate obligations.
