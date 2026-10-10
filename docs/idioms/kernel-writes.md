# Typed objects and source field writes

## Candidate rule and result, 2026-10-10

Arguments carry `PTR_TO_BTF_ID`; trust comes from verified callers or hardware
entry invariants. BTF walks retain types, **not general trust or lifetime**.
The compiler emits ordinary typed reads and each function's exact source write
set, including inlined bodies. L1 checks field identity, width and upstream
BTF bounds; it cannot combine unrelated functions' permissions.

Stock tracing-style reads work. But `btf_struct_access` supplies **neither the
stored-value register nor current subprogram**. Field permission admitted
scalar `7` into `list_head.prev`, through a walked plain BTF pointer with
unproved lifetime. Thus this hook alone is **not a sound write model**.
The candidate refuses multi-function writes and is removed from the kernel;
its isolated diagnostic patch remains. Analysis and limits are unchanged;
no new narrow contract or substitute representation is adopted.

| Four-vCPU control | Verdict / message |
| --- | --- |
| Canonical `device_is_bound`, two-level chain; trusted/untrusted globals | Admitted, 16 instructions each |
| Loaded `task->group_leader` into global `task_prio` | Admitted, trusted RCU and untrusted variants, 9 each |
| Canonical `__bpf_lru_node_move_to_free`, source table | Rejected: `invalid variable offset`, before list writes |
| List `next->prev = new`, allowed / missing / wrong field | Admitted / rejected / rejected: `field missing from write table` |
| Scalar `7` into the allowed pointer slot | **Admitted: unsafe; never executed** |

Separate native/candidate KVM runs of `device_is_bound` match 64 inputs
(four valid topologies repeated sixteen times). Invalid pointers were not
executed: upstream probe-memory JIT exception handling returns zero where
native source can fault. That P4 difference remains open. Writes were load-only.

[All verdicts and identities](../../tests/typed-kernel-memory/README.md).
Raw: `results/u-typed-memory-20261010.tar.gz`, retained `summary.json`.
WK's `212020Z` first failures suggest **4,036 potentially reached functions**,
including 3,609 CPU/context failures: an applicability ceiling, **zero landed
gain**. [Per-CPU](per-cpu-pointers.md).
[Earlier rules/evidence](../history/2026-10-10-kernel-writes-before-typed-control.md).
