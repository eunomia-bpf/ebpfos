# Saved-counter scheduler clock result

Raw: `results/proto-sched-clock-verified-steps-20261012-01/` through
`results/proto-sched-clock-verified-steps-20261012-04/`. Frozen sources,
generic C++ cut, selected IR, objects, native disassembly, stack sizes,
complete read streams, commands, verifier and serial logs remain compressed.
One native KVM guest in `-02` and three BPF guests in `-02`, `-03`, `-04`
actually ran. Native `-02` and final BPF `-04` controllers return zero.
`-03`/`-04` reuse the earlier native output after byte comparisons of both
the emitted native leaf object and static controller; they do not run new
native guests. Their `native-reuse.json.gz` records that reuse.

The [fixed priority list](../../../../../archive/experiments/proto/archive/loops/integer-parser-verified-steps/priority.csv) ranks
`native_sched_clock` eighteenth: WK `20261011T175901Z`, ID 1250, loop-bound
rejection, 12,263 overlapping compiled callers. Other blockers remain; no
isolated admission gain follows. Existing prototype READMEs did not measure
this root. Its specific question is saving the hardware counter *before*
an unbounded per-CPU retry. The input is one leaf from durable canonical
`/workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc`, read in place.
The later prepared WK module is pruned; this does not measure its pipeline.

The source tests its signed static-key count. Positive counts read RDTSC
once, then read sequence, selected offset, multiplier, shift and sequence
again. The low sequence bit chooses one of two conversion banks; the full
32-bit sequence must match before conversion. Other key values use the
configured jiffies expression. LLVM MC decodes one RDTSC, four GS MOV32
loads and one GS MOV64 load. The selected layout has two 16-byte banks and
a sequence at byte 32, within a 40-byte object. GEP displacements come from
LLVM's actual layout; there is no assembly-template matcher.

The native observation clone retains the source arithmetic, branches and
actual counter/GS instructions. It logs the counter and field loads and
stages fixture writes just before each ending sequence read. The writer
changes both banks and increments sequence by one or two; the latter
requires a retry despite unchanged parity. CPU 0 is pinned. GS base is the
relocation delta from the source's `cyc2ns` symbol to the private record,
not the record address itself; [gs.csv](gs.csv) retains both addresses.
These objects populate only the source fields used here, not live Linux
per-CPU allocation or calibration state.

BPF uses typed private map fields for those same accesses and the recorded
native counter for its single pre-loop sample. Native keeps its original
128-bit conversion. The C++ BPF lowering recognizes the expression
`low64((zext64(counter) * zext32(multiplier)) >> zext32(shift))`.
It computes `p0 = low32(counter) * multiplier`,
`p1 = high32(counter) * multiplier`,
`low = p0 + (p1 << 32)` and
`high = (p1 >> 32) + (low < p0)`. It selects the appropriate two-word shift,
including zero and shifts above 63, then retains the original offset add.
No i128 instruction or aggregate counter spill remains in BPF.

The generic cut returns on the actual retry backedge and resumes at its
header. Eleven conservative spills plus six adapter slots make 136 bytes.
Pre-loop counter parts stay saved; subsequent retries only reload conversion
fields. There is no remaining step loop or source retry cap. BPF functions
report zero stack bytes; providers and observation use a 197,888-byte map.

| Calls per entry | BPF slots / JIT bytes | Processed / states | Source reads | Pending | Test-run calls |
|---:|---:|---:|---:|---:|---:|
| 1 | 344 / 1,822 | 716 / 51 | 306,374 | 58,976 | 63,932 |
| 16 | 407 / 2,107 | 768 / 58 | 306,374 | 3,616 | 8,572 |

Unsplit rejects with `-22`, `infinite loop detected at insn 18`, after 104
processed instructions and eight states. Failed-load sizes are unavailable,
recorded as zero; its construction record is 48 bytes. Accepted logs verify
`clock_step` and all three providers independently; the group also verifies
independently. Every processed-instruction limit is 1,000,000. Counts include
diagnostic reads/writes. Test-run totals include completed/invalid checks.

All 1,652 native observed outputs match an independent unsigned-128-bit
model. All 3,304 JIT completions match the complete native event streams,
final conversion fields/control state and full 64-bit result, zero errors.
Per form: 1,638 counter reads, 303,070 GS-field reads, 1,652 key reads and
fourteen jiffies reads. Every pending return follows a complete rejected
sequence attempt, keeps exactly one counter read and preserves the result
sentinel. Completed and invalid phases preserve state. The extractor checks
each bank address, field width/value, sequence transition and final product.

The uninstrumented original runs separately on every final stable fixture.
For the fourteen jiffies cases its result equals the observed result exactly.
For TSC cases, fenced counter samples surround that original call; its result
lies in the corresponding conversion interval, allowing final 64-bit wrap.
It reads at different times, so it is not an exact same-counter comparison:
596 original returns differ from the earlier observed call. Exact JIT equality
is to the recorded observation clone, whose native conversion remains unlowered.

Cases include key -1/0/1/2; sequence 0/1/2 and 32-bit wrap; zero, small and
large multipliers; offset wrap; shifts 0/1/31/32/63/64/95/96/127 and the
other bank's shift; and retries through 1,024. The 144 same-parity histories
test full sequence equality. Extreme shifts and differing stable banks are
source-defined fixtures, not claims about normal Linux producer settings;
the real calibration source usually limits shifts to 31. The largest trace
has 5,127 events, below the 8,192-event diagnostic capacity; no overflow occurs.

Retained failures are separate from that result:

- `-01`: constructor aborts with -6 before any BPF object or guest. Dead
  address GEPs still use `cyc2ns`; deleting them after replacing GS loads
  makes the obsolete import unused.
- `-02`: native passes; libbpf returns -4005 because the cloned adapter
  inherits `.noinstr.text`. No verifier analysis occurs. The adapter's BPF
  subprogram section is corrected; the native source section stays intact.
- `-03`: native is reused; the returning program rejects with -22 at its
  diagnostic reader after 647 processed instructions. Clang combines range
  and alignment checks into `(offset & ~60) == 0`; the checked temporary
  does not bound the address register. The local eight-word diagnostic index
  is explicitly bounded, retaining the original invalid-offset checks.
- `-04`: unchanged native object/controller are reused; both returning
  forms admit and all comparisons pass. No source loop mask or truncation
  is introduced by the reader repair.

These update the existing [loader-section lesson](../../../../../archive/lessons/libbpf-program-section-recognition.md)
and [checked-operand lesson](../../../../../archive/lessons/px2-guarded-count-range-lost-before-loop.md).
LLVM/Clang 18.1.3, BPF v3, QEMU 8.2.2, KVM/four CPUs/1 GiB. All executed
guests use Linux 7.1.8 `b809cfaaf37b-dirty` #63, GCC 13.3.0, built October 3.
Recorded diagnostic stock-verifier image:
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`, SHA-256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
This differs from WK's current L1 context. Native executes the leaf in guest
userspace; BPF executes in the fixture's test-run context, not the original
kernel's no-instrumentation context.

Finite comparisons are not an all-input proof. BPF reads a saved sample,
not live RDTSC; GS imports, CPU retention, typed per-CPU lifetime/authority,
concurrent latch ordering and compiled re-entry remain open. Observation
changes timing and the writer is staged, not concurrent SMP calibration.
There is no cycle measurement, product change or kernel-boot result.
Expanded work is removed only after analysis/CSVs are pushed and archives
checked. Next unmeasured ranked root: `parse_option_str` (12,263 callers).
