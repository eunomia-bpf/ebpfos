# Field-crossing scope evidence (2026-10-02)

The combined planner cut had dropped E2's lock/wait scope candidate and
MemorySSA use/def label from every exact field crossing. Local plans also
dropped those labels for private-state accesses outside the owner closure.
The planner now preserves both labels on every field `handle_call` in the
local and combined cuts, including external source-unit and foreign
private-state sites.

| Object | Local field sites with a named scope / all | Combined named / all |
| --- | ---: | ---: |
| eventfd | 0 / 17 | 0 / 26 |
| pipe | 6 / 183 | 8 / 194 |
| brd | 0 / 0 | 0 / 0 |
| dummy | 0 / 0 | 0 / 0 |

The eight combined pipe candidates are four `spin_lock`, three
`mutex_lock`, and one `prepare_to_wait`; the other 186 pipe and all 26
eventfd field sites have `-` scope. The combined MemorySSA labels are
eventfd 16 uses / 10 defs and pipe 121 uses / 73 defs. E2 derives these
scope candidates from acquire/release dominance and postdominance; it does
not prove lock object identity or protection on every path. These labels
therefore expose missing transaction evidence rather than certify one.

The regenerated contract differs from the previous contract only by these
new labels. Before/after crossings, family counts, BTF comparisons, and
the 337-candidate screen are unchanged. Raw rerun:
`results/p-scope-20261002/`. No new guest execution or verifier admission
is claimed. Arena compat supplies isolation, not verification.
