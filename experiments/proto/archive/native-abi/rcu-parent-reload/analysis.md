# Replacing a parent during an RCU-protected read

**Question.** Can a compiler replace a saved parent pointer with another load
of the parent field while RCU still protects the reader, including after a
nested local scope ends?

**Setup.** One native Linux module in a four-vCPU, 512 MiB KVM guest. A reader
is pinned to CPU 0 and a writer to CPU 1. The reader saves an RCU-published
parent, then waits for the writer. Replacement trials publish a separately
initialized generation-2 parent and queue the generation-1 parent's RCU
callback before acknowledging the reader. Stable controls acknowledge without
changing the field. The reader then reads the saved pointer and reloads the
field inside its outer RCU scope. Each context/scope/control combination runs
32 times.

The contexts are an IRQ-enabled kernel thread and an actual pinned hard-timer
callback. The scope controls use either one read-side scope or an outer scope
containing a nested scope that ends immediately after saving the pointer.
Parents remain allocated until the old parent's callback completes and the
reader finishes; the callback changes its generation to zero. Module exit
drains callbacks with `rcu_barrier()`. No Linux task parent is modified.

**Measured result.** All 256 trials pass; 128 enter from actual hard timers.
In every replacement trial the saved pointer retains generation 1 and its
original payload, while the reload obtains generation 2 and its new payload.
In every stable control both reads obtain the same generation-1 object.

| Reader context | Scope | Replacements with different pointers | Stable controls with equal pointers |
|---|---|---:|---:|
| Kernel thread | One outer scope | 32 / 32 | 32 / 32 |
| Kernel thread | Local scope ends; outer remains | 32 / 32 | 32 / 32 |
| Hard timer | One outer scope | 32 / 32 | 32 / 32 |
| Hard timer | Local scope ends; outer remains | 32 / 32 | 32 / 32 |

There are zero observed callbacks during the protected read, retired saved
objects, payload errors, handshake timeouts or IRQ/preemption boundary
changes. All reader observations report CPU 0. All 128 hard entries report
hard-IRQ context and disabled interrupts; all 128 task entries report neither.
The guest exits successfully without a warning, oops or RCU-stall report.
The CSV retains each trial's coordinated hold and callback interval; those
intervals include scheduling and handshakes and are not pointer-access costs.

**What it teaches.** RCU protects the saved object's lifetime while the field
can select another object. Ending a nested scope does not make the subsequent
reload equal to the saved source value. The earlier
[compiled pointer experiment](../interrupt-rcu-pointers/analysis.md) admitted a
fresh load after a local unlock; this native control supplies the missing
concurrent counterexample to treating that admission as a compiler rewrite.

This is a native experiment: it invokes no BPF verifier or JIT and measures no
BPF admission or overhead. It uses a controlled parent field rather than
`task_struct.real_parent`, and does not prove arbitrary Linux reclamation,
sleepable/NMI behavior, whole-call replacement or correctness on another
architecture. No verifier, product code or kernel checkout is changed.

**Identity and raw path.** Linux
`7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC`, built October 3
23:25:12 UTC, GCC 13.3.0 / GNU ld 2.42; module GCC 13.3.0;
QEMU 8.2.2 with `-enable-kvm -cpu host -smp 4`. The existing native image
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage` is read in place.
The module uses headers/build source from kernel commit `b809cfaaf37b`,
the image's prepared configuration and existing build tools. The small
prepared-header directory is private; image/BTF/IR are never copied.

Raw: [results/px3-rcu-parent-reload-20261010-01/](../../../../../results/px3-rcu-parent-reload-20261010-01).
Compressed console, guest kernel log, module, disassembly, configuration and
source-header archive are retained alongside exact build/KVM commands.
[measurements.csv](measurements.csv) is the adjacent 258-row, 34,637-byte
extract: 256 cases, one result and one guest exit. This README analyzes that
one run; no failed run directories were created. Raw remains retained.

Reproduce from the repository root:
`python3 experiments/proto/archive/native-abi/rcu-parent-reload/run.py --out results/<new-run>`.
The runner builds only this module and launches one guest, never a whole-image
BPF batch. [Lesson](../../../../../archive/lessons/rcu-protection-does-not-freeze-parent.md).
