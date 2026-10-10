# An admitted user-write helper could not perform a kernel store

Stock admission of a helper call does not establish that the helper implements the source operation. A user-memory write helper can accept a program yet refuse every kernel destination, with different errors in task and interrupt contexts.

## What happened

On 2026-10-10 [363b5e11](https://github.com/eunomia-bpf/ebpfos/commit/363b5e11) records six admitted `bpf_probe_write_user` negative controls against confirmed kernel destinations. In four-vCPU KVM they execute 9,600 calls but change no kernel bytes: 4,800 task calls return EFAULT, and 4,800 real hard-timer calls return EPERM. A separate direct store through `bpf_rdonly_cast` rejects with `only read is supported`; read typing supplies no kernel write authority.

The [prototype analysis](../../experiments/proto/nofault-store-prefix/README.md) and [key CSV](../../experiments/proto/nofault-store-prefix/measurements.csv) retain native/compiled snapshots, statuses, contexts and admission/size records. Raw: `results/px3-nofault-store-prefix-20261010-02/`, dirty Linux #63/GCC 13.3, Clang 18.1.3/BPF v3. Instrumented programs have 89 slots and 447/450 JIT bytes, without isolated store timing. Native store controls use a locally compiled Linux C body, not the unexported core copy function. This lane did not rerun the controls.

The later [user-store context prototype](../../experiments/proto/user-store-interrupt-context/README.md)
isolates the context restriction with actual user destinations. Separate
four-vCPU native/BPF KVM guests execute 576 stores, including 192 hard timer
entries. Native `copy_to_user_nofault` and one stock-admitted 22-instruction /
128-byte helper component agree in 192 paired task observations, whether
task IRQs are enabled or disabled. All 96 paired hard observations differ
on status: native stores still succeed on resident RW memory or return
EFAULT for NULL/eight-byte RO crossings; the helper always returns EPERM
and writes nothing. Native hard calls write 768 bytes, compiled hard calls
zero. Each entry retains the waiting user task and a present mm; measured
IRQ/preemption/RCU/page-fault boundaries are unchanged.

The new control uses the same #63 image and Clang 18.1.3/BPF v3, with QEMU
8.2.2 KVM. Passing raw is `results/px3-user-store-interrupt-context-20261010-03/`;
the README and its [CSV](../../experiments/proto/user-store-interrupt-context/measurements.csv)
also analyze two earlier host build failures with no guest or admission.
This separates disabled IRQ flags from actual interrupt context. Resident
user addresses remove the kernel-address failure that could otherwise
confound the comparison. The helper's pre-copy interrupt check explains
EPERM even for a destination that native nofault copying writes successfully.
No NMI, temporary-mm or arbitrary user-access lifetime claim follows.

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
