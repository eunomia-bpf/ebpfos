# Inherited IRQ and RCU state at a compiled entry

**Native carrier diagnostic; zero image-function admission credit.** Four-vCPU
KVM Linux `7.1.8-00269-gb809cfaaf37b-dirty`, GCC 13.3/GNU ld 2.42, build #63,
2026-10-03; image read at `.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`.
Module uses that build configuration/current headers without rebuilding image.
Components/controller: Clang 18.1.3; controller uses existing libbpf archive.

Load three socket-filter arithmetic functions once each: bare, stock IRQ
save/restore, stock RCU lock/unlock. Same loaded programs enter through native
ioctl holding outer RCU lock/preemption disabled, and a pinned hard hrtimer on
CPU 0 using actual hard-interrupt entry. Four negative functions test forged
IRQ flags, missing restore, unmatched RCU unlock and missing unlock; never execute them.

All 36,864 calls match expected values and preserve entry IRQ/explicit RCU
nesting/preemption state. Per function: 4,096 task calls with IRQ enabled/
RCU nesting 1; 8,192 hard-interrupt calls with IRQ disabled/nesting 0.
RCU watches throughout. All four negatives reject `EINVAL`; complete logs
retain initialized-token, unmatched-unlock and unfinished-scope diagnostics.

| Function | BPF instructions / JIT bytes | Task mean ns | Hard-interrupt mean ns |
|---|---:|---:|---:|
| Bare | 5 / 40 | 46.875 | 48.502 |
| IRQ save/restore | 12 / 79 | 62.166 | 54.102 |
| RCU lock/unlock | 8 / 55 | 58.538 | 60.017 |

Bracketed times include clocks/VM noise, not core cycles or entry cost.
Task IRQ maximum: 33,390 ns; hard-interrupt RCU maximum: 26,470 ns.
Fixed order/single run limit comparisons.

Inherited protection differs from permission to release local scope. Stock
verifier accepts balanced pairs without knowing the eventual native carrier;
rejects unowned release even for non-sleepable type. `in_rcu_cs()` treats
non-sleepable programs as protected; explicit unlock checks separate nesting.
Hard-interrupt protection can exist with zero explicit nesting. Entry must
supply the protection assumed by program type; local pairs preserve entry state.

**Open:** RCU pointer dereferences, sleeping operations, interrupted nonzero
nesting, arbitrary closures and end-state entry typing. Native Linux entry,
context storage, timing and outer protection remain outside compiled functions.

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Balanced stock IRQ/RCU prototype | 0 image functions | 36,864 expected arithmetic/state checks; four admission negatives |

[Raw compressed build/disassembly, console, seven verifier logs, summary and commands](../../../../../results/px3-inherited-irq-rcu-20261010-01).
Runner checks archive/negative diagnostics. No canonical IR/BTF/image copies;
temporary builds removed; verifier unchanged.
[Full record and reproduction options](../../../../../archive/history/2026-10-10-proto-inherited-irq-rcu-rounds.md).
[Inherited-protection lesson](../../../../../archive/lessons/inherited-protection-and-local-unlock.md).
[Preservation audit](../../../../../results/docs-cleanup-inherited-irq-rcu-20261010.tar.gz).
