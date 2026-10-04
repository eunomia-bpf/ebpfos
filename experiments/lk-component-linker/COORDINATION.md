# LK integration contract

Rules: [AGENTS.md](../../AGENTS.md). LK owns
`tools/componentizer/component_link/` and this experiment directory.

- **M3:** consume `manifest.json.gz` directly. Its overlapping ownership
  candidates cannot yet be independent replacement packages. Report ambiguous
  memberships; do not silently select an owner. Binding must compare symbol,
  BTF prototype, and the shared read/write type versions.
- **U:** link source IR before native import lowering. A component member
  remains a global, non-inlined definition; an outside callee stays an import.
  Preserve the native dispatch counters when imports lower through U.
- **S:** supply one typed entry per component export, syscall, ops slot or callback.
  Repeat the linker's `--entry` option; entry sections keep their program type.
  Each entry receives its reachable member closure. Shared globals are verified
  once per program and copied once per reachable entry, not per call site.
  `--layout` reports entry users; kernel function-info records measure copies.
  The scalar syscall entry here is an admission
  diagnostic, not a live object entry or BusyBox substitution.
- **R:** count a member only when the linked object passes the verifier and
  the workload exercises its compiled implementation. Per-function admission
  does not establish linked-component admission.

Stock `freplace` attaches an extension entry to a global function of a target
program. `kernel/kernel/bpf/verifier.c:bpf_check_attach_target` rejects an
extension targeting another extension (`Cannot recursively attach`). LK is
testing this on the pinned four-vCPU image before promising arbitrary component
graphs, cycles, or epoch-safe relinking. No verifier changes are planned.

`report.py` selects per-entry copying for the measured shared xorshift member:
two copies versus one export plus two stubs; the copy path is faster on the
diagnostic timing image. This is not a placement decision for unmeasured kernel
members. General cross-component calls in the updated design use L1 handles;
the existing admission code rejects freplace targets (`is_extended`) and shared
maps without package leases. R/S must not publish a bound importer using a seal
obtained before attachment. The multi-entry static linker itself needs no
verifier or kernel change.
