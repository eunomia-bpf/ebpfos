# Nested entry-root accesses (2026-10-02)

`pointer_graph.cpp` reads saved LLVM 18.1.3 IR and follows direct uses from a
selected pointer argument. It reports constant-offset GEPs and pointer loads
without changing IR or BPF bytecode. Raw tool, output and invalid-argument
diagnostic are under `results/p-root-pointer-20261002/`.

| Source function and root | Pointer loads | Other direct reads | Stopping point |
|---|---:|---:|---|
| `hrtimer_active` argument 0 | Two at root +48; one at the loaded pointer +32 | Root +56 once; loaded pointer +16 three times | Nested pointer values need a binding |
| `xfrm_policy_lookup_inexact_addr` argument 0 | One at root +0 | None before the merge | Two PHI uses remain unresolved |
| `xfrm_policy_lookup_inexact_addr` argument 1 | None | Three at root +0 | No nested pointer on these direct paths |

The timer's 80-byte array-map value covers its first load at byte 48. The
loaded value is still a scalar to the stock verifier; the earlier real KVM
probe rejects its dereference. This report identifies the second root edge
without inventing a typed pointer or copying a native address into the map.
The xfrm tree-root pointer reaches a merge that this direct-use analysis does
not follow. A pointer passed through a call, alias, dynamic offset or merge
also needs separate analysis. These are static IR counts, not verifier passes,
execution, object ownership or lifetime proofs. Arena compat safety is
isolation, not verification.

The next generic binding step is to obtain each nested object through a
typed L1 effect or handle with explicit lifetime and synchronization, then
rerun the unchanged source closure against the stock verifier in KVM. The
fixed 139-candidate count remains 35 BPF ELFs and zero admissions; this step
did not rerun that loop.
