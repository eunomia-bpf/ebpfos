# Clearing PTE bits does not reset a cached translation

The [PTE A/D prototype](../../experiments/proto/pte-access-dirty-rearm/README.md)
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
(successful KVM run); its adjacent [CSV](../../experiments/proto/pte-access-dirty-rearm/measurements.csv)
retains both outcomes. Complete register, PTE, page, guard and context checks
pass; compressed raw remains retained. This tests a private single-CPU
alias, not remote shootdown, concurrent page-table mutation, user mappings,
EPT, NMI, reclamation or a BPF replacement. Timing windows include fences,
PTE sampling and clocks rather than isolated instruction costs.
