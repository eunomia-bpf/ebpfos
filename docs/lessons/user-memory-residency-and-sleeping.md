# A valid user mapping can still fail a nofault read

In the four-vCPU KVM syscall-user-memory control, an anonymous page was
mapped but untouched. Each independent read began after `MADV_DONTNEED`,
with `mincore` reporting nonresident. Native `copy_from_user` and a compiled
component using stock `bpf_copy_from_user` returned zero successfully and
made the page resident. Native and BPF nofault reads returned `-EFAULT` and
left it nonresident. Thus mapped address validity did not imply success
without a page fault.

The verifier admitted both helper components as sleepable syscall programs.
The loaded address remained `scalar()`, legal as the copy helper's
`ARG_ANYTHING` input, but its direct dereference was rejected as scalar
memory access. A raw-tracepoint control calling the faulting helper was
rejected with `sleepable helper bpf_copy_from_user#148 in non-sleepable prog`.
The native carrier uses the kernel's sleepable entry wrapper and a real
bounded context buffer; it does not invent pointer authority or IRQ state.

Evidence: [the prototype](../../experiments/proto/syscall-user-memory/README.md)
and `results/px3-syscall-user-memory-20261010-03/`. The experiment tests
ordinary anonymous memory, not swapped/file-backed pages, contention,
signals, user writes or actual task-register typing.

The context and semantic requirements remain in [design.md](../design.md)
P4/P7 and [user-copies.md](../idioms/user-copies.md). Choosing nofault access
avoids resolving a page fault but changes success into failure for this
valid input. Sleepable access can populate the page, but its helper's
partial-copy semantics still differ from the native source. Neither route
establishes a general compiled syscall entry.
