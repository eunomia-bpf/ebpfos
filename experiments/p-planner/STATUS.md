# P planner status (2026-10-02)

- Works: in-Kbuild typed ops/callback inventory, local direct-call closure, weighted min-cut, proposed transaction families, and the documented `contract.yaml` for Z, M1, M2.
- Four external ops slots now resolve by unique external definition and matching LLVM signature: eventfd `noop_llseek`, pipe `iter_file_splice_write`, dummy `eth_mac_addr` and `eth_validate_addr`. Their separate source-unit closures and remaining imports are in the contract; BTF compatibility is unchecked.
- Four-target counts and limitations: `boundary-summary.md` and `boundary-summary.tsv`. The local cuts leave crossing counts unchanged. External entry closures are not yet included in those cuts.
- Raw planner evidence: `results/p-planner-cross-tu-20261002/plan/`, reusing E2/P in-Kbuild records from `results/p-planner-20261001/`. No new guest execution; dynamic weights are from E2's earlier KVM trace.
- Compiler frontier from previous rounds: 35/139 whole-tree candidates emitted BPF ELF; zero reached verifier or takeover. Separate KOperation KVM probes do not establish component execution. See archived `koperations-round-*` summaries.
- Limits: BTF type compatibility, anchor pointer provenance, lock/lifetime proof, dynamic ops registration, and unresolved imports remain open. `brd_device` has no exact owned IR access. Arena compat safety is isolation, not verification.
- Next: include uniquely resolved cross-unit entries in the class's weighted cut, validate typed import bindings and transaction invariants, then feed the contract to generated packages and real KVM admission/differential tests.
