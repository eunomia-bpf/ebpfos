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
| 4 | Open: core soundness, then layout extension. |
| 5 | Open: recovery exactness, ordering, resolution coherence. |
| 6 | Open: implementation map, non-kernel instance, CI. |

`Step` deliberately allows unsafe switches. Later admissibility conditions
will restrict that relation; the reference machine resolves from a snapshot
for the entire operation. An operation can take any number of memory steps;
operations on different threads remain interleaved. The snapshots and thread
maps describe execution history, not added runtime lookups or counters.

This is a sequentially consistent interleaving model, not a formalization of
the Linux weak-memory model, LLVM, the eBPF verifier or machine instructions.
A successful `lake build` checks mathematical proofs, not kernel execution.
