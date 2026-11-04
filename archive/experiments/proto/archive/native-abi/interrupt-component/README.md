# A compiled function in a hard timer interrupt

Question: what entry facts does a non-sleepable, interrupts-disabled function
need, and can it execute in an actual timer interrupt?

Setup: a native test module starts a pinned hard hrtimer on guest CPU 0. Its
callback runs the five-instruction Clang 18 socket-filter component from the
syscall prototype through the Linux JIT. Its request is a real `sk_buff` with
`len` set to the event number. Four-vCPU KVM; 1,024 callbacks, nominal 1 ms
interval. Linux entry and timing remain native; only the arithmetic function
is compiled to BPF. The runner reuses only prototype build/VM orchestration.

Result: 1,024 calls, zero mismatches, always `in_hardirq()`, interrupts disabled
and not preemptible. Four calls also had `in_serving_softirq()` set: the hard
interrupt interrupted an existing softirq context. The original report
wrongly rejected that observation; the corrected report preserves it.
Bracketed mean function time was 183.799 ns, maximum 990 ns, including two
clock reads and VM scheduling effects. Requesting `BPF_F_SLEEPABLE` for the
same socket-filter type failed with `EINVAL` before execution.

What it teaches: non-sleepable admission permits this bounded arithmetic
function, but it does not encode “entered with IRQs already disabled” as a
verifier stack token. The verifier sees the same socket-filter entry type as
in task context; the native test entry supplies the hardirq facts. General
operations need the end-state entry contract, including entry/exit interrupt
state and lock/RCU obligations. Contexts nest: hardirq does not imply that the
interrupted task's softirq state was clear. The sleepable rejection tests a
program-type rule, not a new hardirq verifier capability.

Raw: `results/px3-interrupt-20261010-02/` (`linux-console.log.gz`,
`guest-logs.tar.gz`, `build.log.gz`, corrected `summary.json`). Build-only
failure in `-01/` used `complete` as a variable name, colliding with Linux's
completion function; the prototype now uses `timer_finished`.
Image: existing `.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`, Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, GCC 13.3, build #63, 2026-10-03. Read in
place; no canonical inputs or images copied.

Reproduce: `python3 archive/experiments/proto/archive/native-abi/interrupt-component/run.py --out
results/px3-interrupt-<unique-run>` (optional `--kernel` requires module
support and matching build headers).
