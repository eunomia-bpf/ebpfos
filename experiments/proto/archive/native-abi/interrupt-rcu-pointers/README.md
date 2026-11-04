# Protected pointers at interrupt entry

**Setup.** One four-vCPU KVM guest, a native module and five Clang 18.1.3
BPF v3 components. The module supplies a raw tracepoint, native result oracle
and RCU count. Task entries hold native nesting 1/2/3; a pinned hard timer
interrupts a native busy wait at nesting 0/1/2. Each context/level invokes
each admitted component 512 times. The timer starts after task entries finish;
the stock recursion guard remains in use.

CO-RE resolves three task_struct fields; current task/RCU real_parent supply PID values compared with native, plus before/inside/after scope depths. Task storage checks pointer/value acceptance.

**Result.** All 12,288 compiled calls pass with zero value, storage or depth
errors and recursion misses. All 3,072 native entries preserve IRQ, RCU and
preemption state. All 1,536 timer callbacks run in hard IRQ, with interrupts
disabled and RCU watching.

| Component | Pointer use | Admission | Instructions / JIT bytes |
|---|---|---|---|
| `implicit` | Parent passed to task storage under entry protection | Accepted | 150 / 659 |
| `local` | Parent passed to task storage inside a local RCU scope | Accepted | 161 / 727 |
| `borrowed_read` | Parent loaded inside the scope, scalar field read after unlock | Accepted | 130 / 606 |
| `reload` | Parent reloaded after unlock, then passed to task storage | Accepted | 154 / 694 |
| `stale` | Parent loaded inside the scope, passed to task storage after unlock | `-EACCES` (-13) | Not executed |

The rejection says `R2 type=untrusted_ptr_ expected=ptr_, trusted_ptr_, rcu_ptr_`.
The admitted scalar read also uses an explicitly untrusted pointer in its
verifier trace.

The raw-tracepoint wrapper adds one explicit RCU level: compiled entry depths
are 2/3/4 in task context and 1/2/3 in hard IRQ. Local scopes add another level
and restore the entry level. Native callers retain their original counters.

**What it teaches.** Native protection, entry-wrapper protection and local
scope ownership are distinct. Ending the local scope revokes the saved
pointer's verifier qualifier even though entry protection persists. A fresh
field load regains the RCU qualifier in this non-sleepable entry. Reloading
can observe a different parent in general; this experiment does not establish
that reload is a semantics-preserving compiler rule. It exercises stable live
parents, not reclamation, faulting reads, sleepable entries or NMI.

**Identity and raw path.** Guest Linux
`7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC`, built October 3
at 23:25:12 UTC with GCC 13.3.0/GNU ld 2.42; native module GCC 13.3.0.
The running image's existing verifier/JIT and sysfs-mounted BTF are used
in place. No verifier rule, budget or product path changes.
Passing evidence: [run 03](../../../../../results/px3-interrupt-rcu-pointers-20261010-03), with
compressed console, verifier/kernel logs, component objects, exported
bytecode and exact JIT bytes, plus `summary.json` and the KVM command.
Run `01` retains an unavailable `bpf_task_acquire` call; run `02` retains
all 12,288 delivered calls with the mistaken caller-equals-entry depth oracle.
The public bytecode dump normalizes probe-load modes, so it cannot by itself
identify exception handling.


[Full report/reproduction](../../../../../archive/history/2026-10-10-proto-interrupt-rcu-pointers-rounds.md). [Cleanup audit](../../../../../results/docs-cleanup-interrupt-rcu-pointers-20261010.tar.gz); [CSV](cleanup-interrupt-rcu-pointers.csv).
