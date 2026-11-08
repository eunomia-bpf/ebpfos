# Boundary planner: unresolved imports (2026-10-02)

The committed `contract.yaml` has a weighted cut for eventfd, pipe, brd and
dummy. Its `combined_cut` does not yet give every crossing one of the requested
three classifications. The fourth `unmapped_import` class is explicit evidence
of a missing target or binding, not a runnable handle API.

| Target | Direct external | Helper placed outside cut | Indirect target | Total |
|---|---:|---:|---:|---:|
| eventfd | 1 | 0 | 0 | 1 |
| pipe | 12 | 6 | 6 | 24 |
| brd | 0 | 2 | 0 | 2 |
| dummy | 0 | 0 | 0 | 0 |

The direct external calls include `seq_printf`, `fasync_helper`, page/iterator
operations and pipe support functions. The cut helpers include two brd calls
and six pipe calls. The six indirect pipe calls have no recorded callee target.
Some of these may become L1 effects or handles; a helper may instead move
inside the component. Assigning those outcomes from a symbol name alone would
turn a proposed contract into an unsupported binding. The next planner step is
to recover indirect targets and typed providers from the same Kbuild IR, then
rerun the weighted cut and publish a three-way split with any remaining
unbound transport recorded separately.

This is a static audit of `contract.yaml`; the dynamic site weights come from
E2's earlier KVM trace. No new guest execution or verifier admission is
claimed. Arena compat safety is isolation, not verification.
