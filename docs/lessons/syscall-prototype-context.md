# Context conversion remains part of a compiled entry's ABI

The syscall prototype's Clang BPF component read `__sk_buff.len`; the test
kernel's socket-filter verifier converted that access to `sk_buff.len`.
Its native syscall carrier therefore supplies a real `sk_buff`, not the BPF
source layout. It matched native results over 4,096 inputs; invalid context
and scalar-pointer reads were rejected. Local invocation added 9.790 ns in
this run, while shared-host noise reversed end-to-end syscall medians.

This demonstrates a small scalar entry only. It does not establish general
syscall task/register types or user-pointer authority. Context rules live in
`docs/design.md` P7/P8; the carrier lives only in the prototype.
Evidence: `experiments/proto/syscall-component/README.md`,
`results/px3-syscall-20261010-07/` (compressed raw output and verifier logs).
