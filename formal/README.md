# Scoped live replacement in Lean 4

A self-contained Lean 4 development about running systems with concurrent,
scoped code versions and direct shared-memory access. The general definitions
and theorems are in `Core/`, with no dependency on either instance. The
application source map is in `Instances/EBPFOS/`; the second, in-process
shared-memory instance is in `Instances/PluginHost/`.

This directory can be copied into its own repository unchanged. It requires
only the pinned Lean toolchain; it has no dependency on parent files, kernel
sources, Python tools or downloaded proof libraries.

Build with Lean 4.19.0, without third-party proof libraries or project axioms:

```sh
lake build --wfail
# or: make check
```

The toolchain is installed under `/workspaces/elan`; the release was fetched
from Lean's GitHub release because elan's release-server TLS connection failed.

Progress (2026-10-28):

| Step | Checked statement or remaining work |
|---|---|
| 1 | Definitions: components, versions, global/process/object scopes, finite link journals and saved inverses, operation boundaries, direct shared-memory commands, arbitrary component bodies and interleaved threads. |
| 2 | Defined: exact observable trace equivalence to the fixed-configuration machine, including scope, provider and memory results; infinite-run consistency also stated. |
| 3 | Defined: source write authority, observation-preserving shared-effect independence, coexistence certificates, fixed object bindings, operation-boundary publication, dependency snapshots and quiescent code retirement. `WellFormed` is an initial invariant, not a step premise. |
| 4 | Proved: core preservation, scope isolation, finite and infinite soundness, write confinement; layout soundness for bijective address changes at a quiescent epoch, direct relocated loads/stores, and exact inverse migration. |
| 5 | Proved: exact patch rollback; accumulator recovery across arbitrary independent foreign steps; scoped registry preservation, dependency ordering, fixed resolution throughout an installation episode and refusal of stale preparation; joint thread/registry soundness. |
| 6 | Implemented: [rule/check map](Instances/EBPFOS/README.md) with current code and unmet obligations; a checked tenant-scoped shared-memory plugin instance and unsafe-switch counterexample; GitHub workflow running `lake build --wfail`. CI has not yet been observed running. |

`Step` deliberately allows unsafe switches. `AdmissibleStep` restricts
that relation; the reference machine resolves from a snapshot
for the entire operation. An operation can take any number of memory steps;
operations on different threads remain interleaved. The snapshots and thread
maps describe execution history, not added runtime lookups or counters.

This is a sequentially consistent interleaving model, not a formalization of
the Linux weak-memory model, LLVM, the eBPF verifier or machine instructions.
A successful `lake build` checks mathematical proofs, not kernel execution.

The core proof (`Soundness.lean`) derives the fixed-view simulation from the
initial invariant and patch/stack conditions. It does not take consistency
as a premise. Shared-effect commutation protects coexistence; it is not needed
to reorder memory steps in this theorem, since their order is retained.

The layout extension (`Layout.lean`) proves transport through a bijection on
addresses. Its command lemma shows the transported update is a raw physical
load/store, with identical results. Layout epochs require all threads to be
outside operations and install relocated code together with memory. This is
an extension for field relocation, not a proof of the BTF migration generator.
Added/deleted fields, width changes, selective per-type epochs, first-access
migration and object allocation/free/draining remain open. Core object
bindings are fixed for the modeled object lifetime.

Cordis connection: [arXiv 2608.25512](https://arxiv.org/pdf/2608.25512),
Sections 4.1–4.3, especially Theorems 68, 70 and 71, was read from the PDF.
`Recovery.lean` supplies the inverse-accumulator argument and proves its
independence premise for disjoint finite journals. `Lifecycle.lean` extends
dependency views with scopes: preparing leases can become stale, active and
unloading leases pin their dependency keys, and stale preparation cannot
iterate or activate. Private preparation aborts without changing bindings;
applied effects use `episode_recovery`. This is a scoped journal fragment,
not a transcription of all nine Cordis rules or its instantiation tree.
`System.lean` couples the thread machine and dependency registry through one
binding table and proves joint soundness and preservation.

Recovery is conditional on inverse correctness and independence; the concrete
patch lemmas discharge both for disjoint key journals, including duplicate
writes within one journal. Conflicting/entangled journals require additional
commutation proofs and are not silently admitted. Ordering is a safety result:
providers are present at begin and cannot withdraw a depended-on key while
an active/unloading consumer remains. No fairness, termination of unloading,
progress, serializability or confluence theorem is claimed.

The implementation mapping exposed a required distinction: `Body` and the
write-authority certificate carry the source function/entry as well as the
component version. Being grouped in a component grants no additional writes.
`active_code_resident` and `object_binding_execution` also make code retention
and fixed extant-object binding explicit proved statements.

## Proof entry points

| File | Main checked statements |
|---|---|
| [Soundness.lean](Core/Soundness.lean) | `preservation`, `core_soundness`, `static_soundness`, `infinite_soundness`, `scope_isolation`, `write_confinement`, `active_code_resident`, `object_binding_execution` |
| [Layout.lean](Core/Layout.lean) | `direct_memory`, `migration_preserves_state`, `migration_exact_inverse`, `layout_soundness` |
| [Recovery.lean](Core/Recovery.lean) | `patch_exact`, `inverse_commutes`, `recovery_exactness`, `episode_recovery`, `patch_episode_step`, `rollback_keeps_data` |
| [Lifecycle.lean](Core/Lifecycle.lean) | `registry_preservation`, `begin_ordering`, `withdrawal_ordering`, `resolution_coherence`, `stale_cannot_activate`, `stale_cannot_iterate`, `prepared_abort_exact` |
| [System.lean](Core/System.lean) | `system_simulation`, `system_soundness` |
| [Plugin.lean](Instances/PluginHost/Model.lean) | `checks`, `interleaved_execution`, `consistent`, `swap_twice`, `unsafe_boundary_rejected`, `mixed_has_no_fixed_action`, `independence_not_transitive` |

## Open work in the expanded design

The running-system and mixed-version goals set
stronger targets. The checked trace theorem above is a foundation for those
targets, not a proof of them. Still open:

- Per-scope refinement against a separate system, and cross-scope memory
  non-interference except through declared shared state. Scope isolation of
  **bindings** is proved; it does not imply isolation of heap observations.
- Two-version representation invariants and backward data compatibility;
  composition across arbitrarily many versions from local predecessor checks.
  `independence_not_transitive` proves why adjacent commutation checks alone
  cannot discharge the current pairwise coexistence premise. Additional
  invariant/history conditions must be stated and proved.
- A history-based switch-linearizability theorem. The current semantics
  assumes atomic publication; implementation linearizability is not proved.
- Rollback **availability** while operations and dependencies drain. Exactness
  of an allowed inverse is proved; its eventual eligibility is not. Arbitrary
  nonterminating operations can prevent quiescence without a progress premise.
- A mixed-trust theorem connecting verifier, trusted/native contracts and
  whole-system guarantees; automatic certificates extracted from real code;
  real-code/KVM evaluation. A checked-theorem working paper is maintained by the host project; this library does not depend on it.

The broader layout and lifetime obligations are listed above. No open item
is represented by an axiom or a placeholder proof.

## Validation

A clean local `lake build --wfail` passed on 2026-10-28 with Lean 4.19.0:
nine development modules plus the root import, 1,188 Lean source lines and
60 theorem declarations. The clean build took 45.458 seconds and peaked at
439,968 KiB child RSS on this loaded workspace; this is a proof-build cost,
not a kernel benchmark. A `#print axioms` readback of the main soundness,
layout, recovery, lifecycle and example results used only Lean's standard
foundations (`propext`, `Quot.sound`, and where needed `Classical.choice`).
There are no project axioms, `sorry`, `admit` or `native_decide` declarations.
The CI workflow is configured; a remote CI result has not been observed.
