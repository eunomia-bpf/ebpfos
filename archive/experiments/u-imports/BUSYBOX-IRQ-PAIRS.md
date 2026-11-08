# BusyBox IRQ pair candidate, 2026-10-03

The generic `u-irq-pairs` pass recognizes an exact x86 save/disable pair whose
saved flags flow only to a matching restore call. It clones those source
callees, keeps their lock and unlock work, and supplies a caller-owned stack
slot to the stock `bpf_local_irq_save` and `bpf_local_irq_restore` kfuncs.
Unpaired uses retain their original source body. The table marks the three
exact `pushf; pop`, `cli`, and `sti` forms as candidates so the preflight
optimization lets the compiler decide whether a complete closure is possible.
There is no kernel or verifier change.

The paired 993-function set uses the same Clang/LLVM 18.1.3 linked IR, trace,
bound imports, entry mode, generated KOperation table, and image SHA-256
`1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`.
The F, P, U machine, ABI, and root pass sources compare byte-for-byte equal
between the control and candidate. Only table forms 14, 274, and 295 change
from `unmapped` to `u_irq_pair`; the new pass runs after arena ABI lowering.
Both candidate guest batches reached `F_GUEST_END` on real four-vCPU KVM and
loaded all emitted objects through the stock verifier.

| Matching-image set | BPF compiled | Stock-verifier admitted |
| --- | ---: | ---: |
| Prior control | 159/993 | 59/993 |
| IRQ candidate | 160/993 | 60/993 |
| Change | +1 | +1 |

`__hrtimer_run_queues` is the sole new compilation and admission. Its BPF
object has **no IRQ kfunc calls**. A focused control using the same form table
and a no-op IRQ pass produced a byte-identical object (SHA-256
`4306029c80ab8137443a64cb1c07541016f8bc4061cb9794e3f6bba93e210569`).
Thus this set gain comes from letting a previously blocked closure reach
ordinary optimization and stock verification, not from an executed IRQ pair
rewrite. Other newly attempted closures still fail later codegen.

A separate minimal BPF probe did exercise the pass. It emitted both stock IRQ
kfuncs across two BPF subprogram calls; the four-vCPU guest verifier tracked
the caller's flag slot and admitted the program (`LOAD_RESULT 0`). This is
evidence for the paired lowering mechanism, not for the larger source
closure. The pipe-write slice stays at **4/16 compiled, 1/16 admitted**;
`__wake_up_common_lock` advances past IRQ forms but still has per-CPU asm in
the lock slow path and an indirect callback downstream.

Raw results: `results/u-busybox-irqpairs-20261003/full/` (coverage and both
guest logs), `new-admission/` (focused load), `noop-control/` (causal object),
and `probe-guest/` (paired kfunc load). Large intermediate assembly and guest
initramfs copies were removed. These are synthetic-entry load admissions,
not live replacement of BusyBox calls. Arena compat isolation is not
verification.
