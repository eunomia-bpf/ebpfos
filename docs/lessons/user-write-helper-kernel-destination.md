# An admitted user-write helper could not perform a kernel store

Stock admission of a helper call does not establish that the helper implements the source operation. A user-memory write helper can accept a program yet refuse every kernel destination, with different errors in task and interrupt contexts.

## What happened

On 2026-10-10 [363b5e11](https://github.com/eunomia-bpf/ebpfos/commit/363b5e11) records six admitted `bpf_probe_write_user` negative controls against confirmed kernel destinations. In four-vCPU KVM they execute 9,600 calls but change no kernel bytes: 4,800 task calls return EFAULT, and 4,800 real hard-timer calls return EPERM. A separate direct store through `bpf_rdonly_cast` rejects with `only read is supported`; read typing supplies no kernel write authority.

The [prototype analysis](../../experiments/proto/nofault-store-prefix/README.md) and [key CSV](../../experiments/proto/nofault-store-prefix/measurements.csv) retain native/compiled snapshots, statuses, contexts and admission/size records. Raw: `results/px3-nofault-store-prefix-20261010-02/`, dirty Linux #63/GCC 13.3, Clang 18.1.3/BPF v3. Instrumented programs have 89 slots and 447/450 JIT bytes, without isolated store timing. Native store controls use a locally compiled Linux C body, not the unexported core copy function. This lane did not rerun the controls.

The later [b13cfa9f context control](https://github.com/eunomia-bpf/ebpfos/commit/b13cfa9fb5d77c500418af70f7e2238b1026f668)
removes the kernel-address confound with resident user destinations. Its
distinct trap now has [one file](interrupt-context-versus-disabled-irqs-user-copy.md):
IRQ-disabled task stores agree, while real hard-interrupt stores retain
different bytes/errors despite the same admitted component. [Analysis/CSV](../../experiments/proto/user-store-interrupt-context/README.md)
retain all 576 calls and the two pre-guest failures; no NMI or arbitrary
address-space lifetime contract follows.

## Root cause

[The Linux helper](../../kernel/kernel/trace/bpf_trace.c) checks interrupt context before attempting the user-address copy. It has neither the kernel-store semantics nor authority required by the tested source operation. The verifier correctly distinguishes a readable typed pointer from a writable object; a successful LOAD verdict cannot replace these API and memory contracts.

## Options and trade-offs

Reusing the user helper is easy to emit and stock-admitted but performs the wrong operation for kernel destinations. Reclassifying pointers or widening authority without a proof risks corruption. Faithful kernel stores need actual source widths, ordering, exception continuations and justified destination authority, with substantial compiler/memory-model effort. Keeping this deliberately unsuitable helper as a negative control costs guest testing and exposes the mismatch. These options fit [Design P3/P4/P7](../design.md) only with source behavior and stock safety preserved; no product substitute, verifier change or speed benefit follows.

## Decision and rule location

Linux's helper contract remains in [bpf_trace.c](../../kernel/kernel/trace/bpf_trace.c). [Design Verification/P4](../design.md) owns faithful stores and static authority; [AGENTS.md](../../AGENTS.md) owns separate admission and execution claims. The control adds no product write path.

## Notice it early

Compare actual destination bytes and return statuses after an admitted helper call, in both task and real interrupt contexts. Keep the address space and operation contract explicit. Pair helper results with a direct typed-store negative rather than assuming readable pointers are writable.

## Related lessons

[Store prefixes](nofault-store-prefix-effects.md), [typed memory model](typed-memory-model.md), [copy-prefix effects](kernel-nofault-copy-prefix.md), [test-run versus execution](test-run-not-execution.md).
