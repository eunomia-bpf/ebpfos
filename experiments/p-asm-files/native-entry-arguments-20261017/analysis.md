# Native-entry argument contract composition

| Rule | Functions newly admitted / linked in place | Differential test |
| --- | --- | --- |
| Check argument requirements in the shared native callable matcher, including both generations | **0 new; 9 scheduler entries together; lost0** | Five cold shapes per image: four unsupported-bound cases accepted before now refuse `-EPROTOTYPE`; the plain shape retains |

All ten actual scheduler bodies still verify. The same nine switch together under BusyBox, CPU hotplug and scheduler workers, then restore native through one journal, errors0. `print_dl_rq` retains its prior RCU refusal; individual body hits remain unobserved. [Cold controls](cold-controls.csv), [scheduler cut](scheduler-contexts.csv), [linked counts](linked-in-place.csv), [journal](journal.csv).

Direct-entry preparation omitted an argument check already present in function-view/task-view binding. Moving it into the common matcher closes the gap for ordinal and name-resolved exports. Bounds occur on either scalar formal and in either generation; diagnostic callers satisfy them, but the original native interface does not. These synthetic controls are never installed or executed bare. [Consumer checks](consumer-checks.csv).

Both BPF executable sections are byte-identical and every loaded JIT size retains. All8,518 native prototypes, argument contracts and registration flags retain. No verifier semantics, budgets, call-path instructions or timing study changed. Current function-view/task-view consumers compile; their live execution was not rerun. Mixed task/hardirq/NMI contracts and real mutable ops-family acceptance remain open. [Code](code.csv), [JIT](jit-lengths.csv), [bindings](native-bindings.csv), [flags](native-flags.csv).

Raw: `results/p-native-entry-arguments-20261017/`; [inventory](raw.csv), [identities](identities.csv), [source replay](source-freeze.csv), [toolchains](toolchains.csv). The native image borrows the retained aggregate and complete BTF; canonical IR/BTF/images were not copied.

Retired the superseded pushed native view, machine object and component checkpoint; all41 current thin members remain. [Removals](retirement.csv).

After `3f432a8b9d` pushed the analysis and CSVs, retired **624,717,824 allocated bytes** of owned raw/scratch and the older pushed JIT aggregate. All41 live thin members, one boot view and one P build root retain. [Retirement](post-push-retirement.csv), [live inputs](live-inputs.csv).
