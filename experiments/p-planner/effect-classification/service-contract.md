# Service declaration evidence in the planner contract (2026-10-02)

The planner now accepts the same-build service DWARF report and carries its
native consumer/provider C declarations beside every proposed `L1_service`
import. All 57 local and 57 combined sites across eventfd, pipe, brd, and
dummy have `c_prototype_match` with one native provider definition. The
`do_wait_intr_irq` imports retain their separate bounded lock-handoff IR
evidence.

A fresh planner run from the saved in-Kbuild records and same-build objects
differs from the previous contract only by 114
`native_declaration_evidence` maps. All eight previously committed generated
planner tables are byte identical; the four cuts and 337-candidate screen
are unchanged. Raw output and structural comparison are under
`results/p-service-contract-20261002/`.

The native provider is not a registered L1 binding. The declaration match
does not establish pointer ownership or lifetime, effect semantics, callable
admission, or guest execution.
