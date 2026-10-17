# Inherited irq rcu — retained report

Commands retain their original repository working-directory context.

## Original README

# Inherited IRQ and RCU state at a compiled entry

Question: does arriving in a protected context let a compiled function restore
interrupt flags or unlock RCU without acquiring its own local scope?

Setup: three Clang 18 socket-filter functions compute the same arithmetic
result: bare, stock IRQ save/restore, and stock RCU lock/unlock. One load of
each function supplies the same program to both a native ioctl carrier and a
pinned hard hrtimer on CPU 0 in a four-vCPU KVM guest. The task carrier holds
an outer RCU read lock and disables preemption while invoking each function;
the timer uses actual Linux hard-interrupt entry. Four additional functions
test forged IRQ flags, missing restore, unmatched RCU unlock and missing
unlock. Rejected functions are never executed. No verifier changes.

Result: all 36,864 calls returned the expected value and preserved entry IRQ,
explicit RCU nesting and preemption state. Each function had 4,096 task calls
with IRQs enabled and RCU nesting 1, plus 8,192 hard-interrupt calls with IRQs
disabled and nesting 0. RCU was watching throughout both contexts. All four
negative functions failed admission with `EINVAL`; full verifier logs retain
the initialized-IRQ-token, unmatched-unlock and unfinished-scope diagnostics.

| Function | BPF instructions / JIT bytes | Task mean ns | Hard-interrupt mean ns |
|---|---:|---:|---:|
| Bare | 5 / 40 | 46.875 | 48.502 |
| IRQ save/restore | 12 / 79 | 62.166 | 54.102 |
| RCU lock/unlock | 8 / 55 | 58.538 | 60.017 |

These are bracketed function times, including clock overhead and VM noise,
not core cycles or entry-path costs. Task IRQ-pair maximum was 33,390 ns;
hard-interrupt RCU-pair maximum was 26,470 ns. Fixed invocation order and one
run limit cost comparisons.

What it teaches: inherited protection and permission to release a local
scope are separate facts. The stock verifier accepts these balanced pairs
without knowing which native carrier will call them, and rejects unowned
release even for a non-sleepable type. Source inspection shows that
`in_rcu_cs()` treats non-sleepable programs as protected, while explicit RCU
unlock checks a separate nesting count. Hard-interrupt protection can exist
with zero explicit RCU nesting. An entry must supply the protection its
program type assumes; a local pair preserves that entry state. This control
does not test RCU pointer dereferences, sleeping operations, interrupted
nonzero RCU nesting, arbitrary call closures or end-state entry typing.

Raw: `results/px3-inherited-irq-rcu-20261010-01/` contains compressed build
output/disassembly, console and the seven verifier logs, plus `summary.json`
and recorded commands. The runner verifies the compressed guest archive and
the intended negative diagnostics. Image read in place:
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`, Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, GCC 13.3/GNU ld 2.42, build #63,
2026-10-03. External module uses that existing build configuration with the
current kernel headers; this is a bounded native-carrier control, not a
rebuild of that image. Component/controller compiler: Clang 18.1.3;
controller uses the existing libbpf archive. No canonical IR, BTF or images
copied; temporary builds are removed.

Reproduce: `python3 experiments/proto/archive/native-abi/inherited-irq-rcu/run.py --out
results/px3-inherited-irq-rcu-<unique-run>`; optional `--kernel` selects a
module-capable kernel build. Native Linux entry, context storage, timing and
the caller's outer protection remain outside the compiled functions.
