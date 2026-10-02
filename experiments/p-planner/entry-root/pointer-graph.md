# Nested entry-root accesses (2026-10-02)

`pointer_graph.cpp` reads saved LLVM 18.1.3 IR and follows uses from a
selected pointer argument. It reports constant-offset GEPs and pointer loads
without changing IR or BPF bytecode. Raw direct-path output and the
invalid-argument diagnostic are under `results/p-root-pointer-20261002/`;
the follow-up merge-path output is under `results/p-root-merge-20261002/`.

| Source function and root | Direct pointer loads | Candidate after merge | Other direct reads |
|---|---:|---:|---|
| `hrtimer_active` argument 0 | Two at root +48; one at the loaded pointer +32 | None | Root +56 once; loaded pointer +16 three times |
| `xfrm_policy_lookup_inexact_addr` argument 0 | One at root +0 | One pointer load and two scalar reads | None before the merge |
| `xfrm_policy_lookup_inexact_addr` argument 1 | None | None | Three at root +0 |

The timer's 80-byte array-map value covers its first load at byte 48. The
loaded value is still a scalar to the stock verifier; the earlier real KVM
probe rejects its dereference. This report identifies the second root edge
without inventing a typed pointer or copying a native address into the map.
The xfrm tree-root pointer reaches PHI merges. The follow-up report traverses
them to expose candidate later accesses, marking their paths with `?` and
their access status `candidate_after_merge`. It also reports a dynamic offset
as unresolved. The merged pointer's origin and type remain unknown; the
candidate offsets are relative to that unknown pointer. A pointer passed
through a call, alias or dynamic offset needs separate analysis. These are
static IR counts, not verifier passes,
execution, object ownership or lifetime proofs. Arena compat safety is
isolation, not verification.

The timer's direct-path output is byte-for-byte unchanged by merge traversal.
The next generic binding step is to obtain each nested object through a
typed L1 effect or handle with explicit lifetime and synchronization, then
rerun the unchanged source closure against the stock verifier in KVM. The
fixed 139-candidate count remains 35 BPF ELFs and zero admissions; this step
did not rerun that loop.
