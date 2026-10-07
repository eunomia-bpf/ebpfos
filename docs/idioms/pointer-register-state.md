# Pointer register state

Whole-function MC lifting represents general registers as integers. A pointer
that advances in a copy or fill loop therefore becomes an integer PHI and
integer additions, followed by an `inttoptr` at each memory instruction.
The stock BPF verifier needs the pointer capability to survive this sequence.

The C++ `ebpfos-pointer-register-state` function pass recovers pointer SSA
from a complete integer graph. Its seeds are full-width `ptrtoint` operations,
including constant expressions that refer to existing data globals;
its edges are scalar addition/subtraction, PHIs and selects. Every incoming
PHI/select arm must belong to the graph, and each graph must reach a seed.
Pointer-derived arithmetic offsets, mixed pointer/scalar arms, truncated
addresses, non-integral address spaces and shorter GEP index widths are excluded.
Integer arguments and integer loads remain integers; their values do not
acquire pointer authority.

On an integral address space with equal integer, pointer and index widths,
a non-inbounds byte GEP computes exactly the seed address plus the original
scalar offset modulo that width. Pointer PHIs/selects choose the same incoming
address as their integer counterparts. Induction on executed SSA edges proves
the same address at each memory use, including loop backedges. Construction
first checks the entire cyclic graph, then creates pointer PHIs before filling
their edges, preserving dominance. No alignment, allocation bounds, memory
effects, execution caps or verifier assumptions are added. Existing integer
uses retain their original computations.

The host diagnostic compares argument-rooted and global-rooted loaded bytes
over 165 forward, backward, repeated
address and empty-loop cases, and checks modular address selection/subtraction
and excluded forms. These are LLVM diagnostics; assembly execution and stock
admission require the separately recorded KVM pilots.
