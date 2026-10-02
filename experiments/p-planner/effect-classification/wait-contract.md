# Wait IR evidence in the planner contract (2026-10-02)

The planner now accepts the provider and caller IR audit TSVs as optional
inputs. Its generated `contract.yaml` carries their bounded statuses in the
four local/combined `do_wait_intr_irq` imports for eventfd. The provider
status is `same_operand_ordered_block`; `eventfd_read` and `eventfd_write`
each have `held_on_all_reachable_paths` for the exact SSA lock operand.
The existing `must_lock: '-'` label remains visible because it describes
E2's separate field-path analysis.

The contract was regenerated from the saved in-Kbuild E2 and P records,
dynamic E2 counts, same-build `vmlinux`, and same-build object DWARF. The
only difference from the previous contract is four `ir_evidence` maps.
Boundary, BTF, import, coverage, taxonomy, and service-gap tables compare
byte-for-byte with the committed copies. The four-target cut and the
337-candidate screen are unchanged.

The reports are scoped to this build and exact SSA operands. They do not
establish pointer aliasing or lifetime across sleep, an L1 wait service
binding, verifier admission, or guest execution. Raw regenerated output and
comparison logs are under `results/p-wait-contract-20261002/`.
