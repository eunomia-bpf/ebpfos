# Native-entry RCU context requirements

| Rule | Newly admitted / linked in place | Differential test |
| --- | --- | --- |
| Retain implicit RCU assumptions in verified subprogram metadata; check the reachable native-entry closure | 0 new; **9 scheduler entries linked together**, down from 10; `print_dl_rq` withheld | **12,288 native PID/input comparisons per image, zero differences**; three invalid cold-link shapes refuse |

Kernel `51608ae99582` records the existing verifier context query without changing its answer, states, budgets or emitted instructions. Cold checks include callees and address-taken callbacks. Explicit nested RCU/reference handling and an independent export with an unrelated diagnostic loader retain admission. [Cold controls](cold-controls.csv), [all ten scheduler exports](scheduler-contexts.csv), [reference/lifetime verdicts](reference-verdicts.csv).

`print_dl_rq` uses `cpu_rq(cpu)->rd`; its compiled walk relied on implicit RCU. The ten-entry batch refuses before publication. The other nine switch together under BusyBox, CPU hotplug and RR workers, then restore native through one journal, errors0. Individual body hits remain unobserved. [Linked counts](linked-in-place.csv), [journal](journal.csv).

Both executable BPF sections are byte-identical; every loaded function retains its JIT size. All **8,518 prototypes, argument contracts and registration flags** retain, including 183 sleepability and two RCU checks. New verifier-private fields fit audited padding and acquire no compiled-code export. [Code](code.csv), [JIT sizes](jit-lengths.csv), [bindings](native-bindings.csv), [layouts](layouts.csv).

Diagnostics caught a moved bitfield, deleted thin-archive members, stale initcall selection and fresh DWARF losing full `fown_struct` descriptions. Rebuild exact owning units, refresh all283 initcall selectors, retain the complete ABI and rebind storage coordinates. [Diagnostics](diagnostics.csv), [initcalls](initcalls.csv).

Raw: `results/p-native-entry-context-20261017/`; [inventory](raw.csv), [identities](identities.csv), [toolchains](toolchains.csv). The two older pushed image views were retired ([removals](retirement.csv)). Full locking/reference inference, mixed task/hardirq/NMI composition and real mutable ops-family acceptance remain open. No new timing study.

After `fcb5f8be0f` pushed the analysis and CSVs, removed **992,858,112 allocated bytes** of owned raw/scratch. The checkpoint keeps all41 live thin members, one native view and frozen sources in one P build root. [Retirement](post-push-retirement.csv), [live inputs](live-inputs.csv).
