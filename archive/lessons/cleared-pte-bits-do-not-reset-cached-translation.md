# Clearing PTE bits does not reset a cached translation

Clearing hardware accessed/dirty bits in memory does not make a cached
translation report later accesses again. Testing only final page bytes can
also miss a real same-value write and its page-table effects.

## What happened

On 2026-10-10 [c39641927](https://github.com/eunomia-bpf/ebpfos/commit/c39641927354ac8273c485d601e74a8f714ac4b6)
published the failed build and completed native control. The separate
[host-failure assessment](../history/data/px3-pte-access-dirty-rearm-20261010-01.md)
and [guest assessment](../history/data/px3-pte-access-dirty-rearm-20261010-02.md)
keep their outcomes distinct.

The [PTE A/D prototype](../../experiments/proto/archive/native-abi/pte-access-dirty-rearm/analysis.md)
runs 384 native cases / 192 actual hard-timer callbacks in a real KVM AMD
guest. Every case warms a private translation with a same-value store,
then clears hardware accessed and dirty bits while keeping the PFN and
all other leaf-PTE bits unchanged. No other CPU accesses that alias.

Without INVLPG, all 192 samples retain A=D=0 after the tested operation,
including 32 real byte loads and 32 real byte stores. With INVLPG, loads,
CLFLUSH and both tested prefetches set A without D; stores set both. NOP
leaves both clear. All page bytes remain unchanged, even when hardware
sets dirty after the same-value store. The PTE is captured before cleanup
and data inspection; inspection uses a separate direct alias.

Clear A/D bits cannot alone establish that a warmed page has not been
read or written again. The [primary optional-invalidation reference](https://cdrdv2-public.intel.com/812386/253668-sdm-vol-3a.pdf#page=159)
explains cached translation state after clearing those bits. A compiler
must preserve the source's PTE writes, invalidation and subsequent access
order, including hardware-owned page-table effects distinct from changes
to data bytes. The prefetch results are observations, not guaranteed hint
completion or cache-placement claims.

The README analyzes `results/px3-pte-access-dirty-rearm-20261010-01/`
(failed host build) and `results/px3-pte-access-dirty-rearm-20261010-02/`
(successful KVM run); its adjacent [CSV](../../experiments/proto/archive/native-abi/pte-access-dirty-rearm/measurements.csv)
retains both outcomes. Complete register, PTE, page, guard and context checks
pass; compressed raw remains retained. This tests a private single-CPU
alias, not remote shootdown, concurrent page-table mutation, user mappings,
EPT, NMI, reclamation or a BPF replacement. Timing windows include fences,
PTE sampling and clocks rather than isolated instruction costs.

## Root cause

The hardware retains translation state after memory's A/D bits are cleared;
the paired local-invalidation control changes whether the measured access
rearms them. Unchanged page values do not imply no store. This is a bounded
single-CPU observation with the PTE sampled before cleanup; extrapolation to
remote CPUs, cache-hint completion or reclamation would be inferred rather
than measured. [Setup and complete audit](../../experiments/proto/archive/native-abi/pte-access-dirty-rearm/analysis.md).

## Options and trade-offs

These compiler choices are inferred from the source control. Treating a PTE
write as an ordinary data store is easy but misses hardware state and the
source's invalidation order. Preserving source PTE updates, local invalidation
and accesses retains Linux's observable protocol, with per-opcode lifting and
ordering proof effort. Inserting invalidation everywhere adds machine work
and changes the source's sampling behavior; it is not licensed by a passing
local control. Ignoring same-value stores loses hardware dirty effects.
KOperations must state the actual instruction's effects; a stock typed pointer
check alone establishes no TLB protocol. This fits
[Design P1/P4/P8 and KOperations](../../docs/design.md), without a verifier budget
change. Instrumented windows do not establish the performance of any lowering.

## Decision and rule location

The existing source-faithful MC/KOperation and ordering requirements remain in
[the design](../../docs/design.md). The prototype supplies a local negative control
for A/D observations, not a product lowering or admission gain. Its native
instruction expectations and cleanup live in the
[probe and analysis](../../experiments/proto/archive/native-abi/pte-access-dirty-rearm/analysis.md).

## Notice it early

Record whether the translation was warmed and invalidated, sample the PTE
before cleanup, and inspect data through another alias. Pair same-value stores
with loads/NOP and retain full PTE bits. Separate required load/store verdicts
from optional hint observations and keep the first failed host build.
[Measured fields](../../experiments/proto/archive/native-abi/pte-access-dirty-rearm/measurements.csv).

## Related lessons

[Immediate warmed translations](pte-fence-versus-tlb-invalidation.md),
[cache faults](cache-flush-is-not-a-nonfaulting-prefetch.md),
[PTE printing types](pte-value-print-format-type.md).
