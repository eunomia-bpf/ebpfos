# BusyBox matching-image per-CPU import result (2026-10-02)

The generic machine-import pass now recognizes a 64-bit x86 GS read from a
per-CPU global. For a direct field read it calls stock helper
`bpf_this_cpu_ptr()` (154) on an external BTF ksym and reads through the
returned typed pointer. For Clang's `this_cpu_off + &global` address pattern
it replaces the integer address construction with the same helper. A split
closure's copy of the native global becomes an external declaration; it does
not create component-owned per-CPU state. Other GS forms remain unmapped.

Paired full runs used the same 1,021 BusyBox-executed functions and linked IR,
Clang/LLVM 18.1.3, KOperation table, and real four-vCPU KVM image. Image
SHA-256: `9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`.
The control uses the preceding machine import pass; the candidate changes
only the 64-bit per-CPU read rule. The pass revision for the other compiler
stages is `8245772a147826a6ea65259885265cb74aed248b`.

| Run | BPF compiled | Stock verifier admitted |
| --- | ---: | ---: |
| Control | 104 | 12 |
| Candidate | 107 | 13 |
| Change | +3 | +1 |

New BPF objects: `__hrtimer_setup`, `hrtimer_reprogram`, and
`rcu_is_cpu_rrupt_from_idle`. Only `rcu_is_cpu_rrupt_from_idle` gains stock
verifier admission. `hrtimer_reprogram` reaches `verifier_invalid_access`
on its unproven entry `timer` pointer; `__hrtimer_setup` stops at an unrelated unresolved
external BTF import. No compiled object or admission is lost. The paired
preflight differs for exactly these three selected functions (15,277 to
15,214 blocked functions across the entire linked IR).

Raw coverage, BPF objects, and guest loader/verifier logs:
`results/u-busybox-percpu-20261002/{control,full}/`. The preceding
same-image set without U machine imports was 101 compiled / 12 admitted;
the paired control isolates this change from those earlier U mappings.
Admission is a synthetic-entry load, not live component execution. Arena
compat isolation is not verification.
