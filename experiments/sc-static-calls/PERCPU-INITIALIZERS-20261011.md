# Retain original per-CPU callback initializers

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Retain original initializer values and referenced symbols when exposing a per-CPU template; consume them through normal source-layout and prototype checks | WK pending; leading APIC/clock sets remain open | 84 compiler controls pass; KVM comparison pending |

The frozen C++ comparison materializes only `__schedule`, `finish_task_switch`
and `switch_hrtimer_base`, all frozen CORE members. It recovers the literal
`hrtimer_bases.csd.func = retrigger_next_event` and five NULL callback entries
in `runqueues`. Four field summaries lose missing-initializer uncertainty;
all ten unknown writer records and all three bodies' instruction counts stay
identical. Canonical IR/BTF and queued descriptor image `675d31bd1` are read
in place. Other source effects keep the sets open; this scope predicts no
immediate admission gain.

Both existing compiler suites pass. Added controls cover actual stores,
multiple initialized objects, erased code bits, missing/malformed effects,
bitcode transport and LLVM liveness. Metadata alone loses address-taking and
the function under `GlobalDCE`; ordinary retained references preserve both.
A singleton binds directly; a declaration is never encoded as initialized
storage. Initial harness compile/header/extract failures are retained.

Completed WK `002309`: **2,958 own-body / 2,737 closure-complete**;
APIC read/write and clock read block **9,314 / 9,313 / 9,310** compiled roots,
overlapping. No SC-owned admission loss or new full batch/guest execution.

[Key data](percpu-initializers-20261011.csv). Raw:
`results/sc-core-addresses-20261011/`, retained as
`results/sc-core-addresses-20261011.tar.gz`: frozen sources, commands,
paired JSON, controls, failures and saved WK rows.
