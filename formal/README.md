# Scoped live replacement in Lean 4

This is the general formal lane described in
[consistency.md](../docs/design/consistency.md). Repository rules remain in
[AGENTS.md](../AGENTS.md). No product code is changed.

Build with Lean 4.19.0, without third-party proof libraries:

```sh
cd formal
ELAN_HOME=/workspaces/elan /workspaces/elan/bin/lake build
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
| 6 | Open: implementation map, non-kernel instance, CI. |

`Step` deliberately allows unsafe switches. Later admissibility conditions
will restrict that relation; the reference machine resolves from a snapshot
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
