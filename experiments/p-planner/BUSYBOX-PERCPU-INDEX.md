# Indexed per-CPU pointer lowering, 2026-10-03

The machine-import compiler pass now recognizes the native `__per_cpu_offset[cpu] + &percpu_global` address form for a declared per-CPU global. It calls stock BPF helper 153 (`bpf_per_cpu_ptr`) with the global's BTF ksym and the 32-bit CPU index, then checks the nullable result before dereference. This keeps pointer provenance visible to the stock verifier. No verifier semantics or limits changed.

A paired, complete 993-function run used the same LLVM 18.1.3 linked IR and Linux 7.1.8 KVM image in both arms (image SHA-256 `1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`). The frozen control uses machine imports at `c0ee2314`; the candidate adds this rule. Both arms use the same P KOperation pass, ABI pass, entry-root pass, closure, and synthetic `syscall` load probe. Raw inputs, per-function coverage, verifier logs and QEMU exit codes: `results/p-percpu-index-20261003/full/`. All six guest batches reached `F_GUEST_END` with QEMU exit code 0.

| Arm | BPF compiled | Stock verifier admitted |
| --- | ---: | ---: |
| Control | 233 / 993 | 76 / 993 |
| Candidate | 233 / 993 | 77 / 993 |

`choose_idle_cpu` (ID 4499) changed from `verifier_pointer_type` to admission. `cpu_util` (4501) and `rcu_watching_snap_save` (5887) moved from pointer-type rejection to a later `verifier_invalid_access`; no admission was lost. The separate latest scalar-callee set run reports 230 compiled and 77 admitted, using a different frozen root and machine configuration (`results/s-busybox-scalar-callees-20261003/full/`); these paired deltas must not be added to that run without retesting the combined configuration.

These are standalone load probes. Verifier admission is not execution of the copied function in the BusyBox call path. The pipe-write slice remains a priority for a composed run.
