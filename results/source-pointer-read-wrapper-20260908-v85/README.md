# Source pointer read wrappers, 2026-09-08

The image generator wraps direct global pointer loads in shared noinline
functions before provenance analysis. The storage analysis previously treated
these as general calls and rejected differing slot arguments across call sites.
It now recognizes an exact internal/private load-argument/return-load body and
records each actual call as the observation of its own slot. Calls remain intact,
including the underlying volatile, alignment and atomic ordering semantics.
No helper name or initializer value confers object identity or write authority.

24 production C-API analysis tests pass. A compiled host execution retains both
shared helper calls and its volatile aligned load; selecting two live origins
produces 40,58,40. Extra writes and different return values do not receive this
read-only summary. The existing mixed-slot test now verifies one slot's single
origin and observation, without conflating the other slot's origin.

The actual v82 LLVM contains1663 matching calls over260 global slots.
Production pointer materializations remain0: this removes generator-induced
opacity but does not solve dynamic allocation/publication/lifetime closure.
The last real four-vCPU compiler run remains v82's scalar-cache rejection in
slab_alloc_node. No KVM or BusyBox success is claimed and the unchanged failure
was not rerun. Continue with an LLVM-derived post-init publication contract and
explicit admitted object roots, preserving original loads and reclamation.
