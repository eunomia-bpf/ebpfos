# Enforce source contexts during native registration

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Infer and apply native context requirements in the shared image builder; publish the resulting catalog | 0 originals; 5 real scheduler boundaries strengthened | KVM: one generic boundary admits only the sleepable caller after repair; 5 other contexts now refuse, all load-only |
| Preserve inherited contracts and the call path | 9 existing scheduler entries retained together per image; new 0/lost 0 in this set | 8,192 user-copy and 49,152 PID/reference comparisons across both images, 0 differences |

Configured effects now flow through the existing C++ inference and stock KF_SLEEPABLE registration. This run uses the 821-body native scheduler cut; outside functions keep their existing contracts. All 8,518 IDs/prototypes and every old flag retain. Required context/reference entries grow 186→191; native sleepability checks 183→188. The exported catalog matches the applied generated list. Inference is conservative and positive-only; absent effects establish no context safety.

Exactly 5 metadata bytes change against the previous image. BTF and 6,820,135 executable bytes are identical. The valid boundary JIT remains 29 bytes/10 instructions, with one direct E8 to the actual native symbol and 0 added instructions. No latency study. The older aggregate needs 178 flag restorations/additions during relink; that is not 178 new checks against the prior booted image.

Six caller contexts cover non-sleepable, sleepable, RCU, preemption, IRQ-disabled and nested RCU/preemption scopes. Unsafe controls never execute. Initial JIT export reused returned info counts and stopped the context diagnostic with rc2/unlogged errno; independent copy/lifetime/switch checks passed. A fresh zeroed request repairs export; the context rerun and complete derived-image run pass. Both images retain 14 lifetime refusals and 2 admitted, unexecuted untrusted-probe controls.

Scheduler linked in place: 9 retained together under BusyBox/hotplug/workers/two generations/rollback, errors 0; individual hits and new admissions are unmeasured. Mixed task/hardirq/NMI locking and mutable-ops acceptance remain open; print_dl_rq stays withheld. LLVM 18.1.3, KVM Linux 7.1.8 L1, inherited subprogram cap 2048 versus upstream 256. No new kernel code, verifier semantics/budget, native entries or whole-image BPF batch. Raw: `results/p-native-context-registration-20261017/`; completed context receipts `kvm/before-context-fixed/`, complete derived run `kvm/after/`. Adjacent CSVs retain small key data and identities.

Passed artifacts: [boot image](/workspaces/repository/.build/p-native-binding-bulk-20261014/string-contracts/entry-intake/slot-coalesce/native-context-registration/image/arch/x86/boot/bzImage), [checked catalog](/workspaces/repository/.build/p-native-binding-bulk-20261014/string-contracts/entry-intake/slot-coalesce/native-context-registration/image/native-list/linux/ebpfos_native_set.def).

After `b538dd9f6d36` and its analysis/CSVs were pushed, retired 370323456 allocated regular-file bytes of owned raw/scratch. The passed image/catalog, compressed replay/raw output, complete local compiler include closure, one P build root and all 41 active thin members remain. [Removal manifest](retirement.csv).
