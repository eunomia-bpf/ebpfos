# IRQ state requirements

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Existing MC IRQ-region proof; candidate withheld | 0. WK `081925` has 90 CLI and 43 STI first failures. No new lowering ships | Host inspection only; no KVM or verifier load |

[Key CSV](irq-context-screen-20261011.csv) cites
`results/p-irq-context-screen-20261011/`, compressed alongside it. A C++ MC
query inspects the 133 named failures; eleven selected original units retain
their source. Only `wake_up_if_idle` runs the first three frozen WK stages:
O2 retains the address-zero exit that bypasses restore, and CLI/STI still
fail code generation. A non-null runqueue address was not assumed.

Core allocator and printk paths pass or store saved flags across calls:
`free_one_page`, `___ratelimit`, `prb_reserve_in_last`, and nested commits in
`vprintk_store`. A local stack IRQ token does not implement that source state.
These remain P7 execution-context requirements. CPU-frequency code also has
unsafe MSR recovery, so relaxing its restore-arm shape alone is insufficient.
No compiler change, whole-image rerun or admission attribution. The all-120
[assembly handoff](batch-handoff-20261011.md) and matching narrow-exchange
bindings remain ready for WK. The corrected WK `081925` delta reports four
U-owned registration losses and no P-owned admission loss.
