# P planner status (2026-10-02)

- Works: in-Kbuild typed ops/callback inventory, direct-call entry closure, weighted min-cut, proposed transaction families, and the documented `contract.yaml` for Z, M1, M2.
- Four external ops slots resolve by unique external definition and matching LLVM signature: eventfd `noop_llseek`, pipe `iter_file_splice_write`, dummy `eth_mac_addr` and `eth_validate_addr`. BTF compatibility is unchecked.
- The four-target `combined_cut` includes the external entry source-unit closures, matched E2 dynamic field weights, static call/import costs, and private-state sites outside the closure. Results: `boundary-summary.md` and `boundary-summary.tsv`; combined crossings are eventfd 34→34, pipe 275→273, brd 7→4, dummy 5→5.
- Raw planner evidence: `results/p-planner-cross-tu-20261002/combined-plan/`, reusing E2/P in-Kbuild records from `results/p-planner-20261001/`. No new guest execution; dynamic weights are from E2's earlier KVM trace.
- Compiler frontier from previous rounds: 35/139 whole-tree candidates emitted BPF ELF; zero reached verifier or takeover. Separate KOperation KVM probes do not establish component execution. See archived `koperations-round-*` summaries.
- Limits: BTF type compatibility, anchor pointer provenance, lock/lifetime proof, dynamic ops registration, and unresolved imports remain open. `brd_device` has no exact owned IR access. The 337-candidate coverage screen still uses local cuts; the four combined cuts are separate. Arena compat safety is isolation, not verification.
- Next: validate typed import bindings and transaction invariants, then feed the combined contract to generated packages and real KVM admission/differential tests. Continue generic KOperation coverage where those bindings block entry admission.
