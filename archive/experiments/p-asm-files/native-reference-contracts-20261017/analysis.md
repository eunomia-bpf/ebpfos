# Source-derived native reference contracts

| Rule | Functions newly admitted / linked in place | Differential test |
| --- | --- | --- |
| Inherit stock `KF_RELEASE` only through an exact forwarding body and image prototype; apply it in the image builder | **0 original bodies; one pinned-reference graph newly verifies; 9 scheduler entries retained together, lost0** | **32,768 native PID/input comparisons, zero differences**; seven lifetime negatives refuse |

The8,518-entry scan selects `bpf_task_release → put_task_struct_rcu_user`; six unsupported release shapes remain unmodeled. Native `get_task_struct` changes `usage`, while stock task references use `rcu_users`: pointer type alone cannot unify them. Thirteen host controls reject extra effects, interior arguments, changed prototypes/contracts and unrelated counter domains. [Forwarder](forwarders.csv), [domains](source-reference-domains.csv), [host controls](host-controls.csv).

The real native release now accepts a reference pinned under RCU and released after unlock. Borrowed release, double release, interior release, leaks and expired-borrow acquisition remain rejected; invalid controls are load-only. Final task-context runs use before/native/stock graphs, with explicit nested scopes. [Verdicts](verdicts.csv), [comparisons](differential.csv).

The105-byte caller JIT uses a direct `E8` into the original native function. Relative to the stock wrapper path it bypasses three native instructions/14bytes:ENDBR64,NOP,tail jump. No timing study. [Caller instructions](jit-instructions.csv), [bypassed instructions](bypassed-instructions.csv), [delta](code-delta.csv).

The integrated builder infers the contract without a hand-edited entry or context file. All8,518 prototypes/BTF graphs retain; only one release bit changes versus the before image, preserving183 sleepability and two RCU requirements. The unchanged scheduler object switches9 entries together under BusyBox/hotplug/workers and restores native,errors0; individual hits remain unobserved. `print_dl_rq` retains its prior RCU refusal. [Flags](changed-flags.csv), [sections](sections.csv), [linked set](linked-in-place.csv), [journal](journal.csv).

Raw:`results/p-native-reference-contracts-20261017/`; [inventory](raw.csv), [identities](identities.csv), [diagnostics](diagnostics.csv), [toolchains](toolchains.csv). Existing Linux7.1.8 L1 image; inherited2,048-subprogram cap versus upstream256 unchanged. No verifier/kernel change or canonical data copy. Full locking inference,mixed task/hardirq/NMI and real mutable-ops acceptance remain open.

After `7dfe080400` pushed the analysis/CSVs,removed **709,271,552 allocated bytes** of own raw/scratch. All41 live thin members,one boot view and one P build root retain. [Retirement](post-push-retirement.csv), [live inputs](live-inputs.csv). Last-reference reclamation was not exercised.
