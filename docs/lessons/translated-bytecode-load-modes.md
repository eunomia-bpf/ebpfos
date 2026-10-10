# Exported bytecode normalizes fault-protected load modes

The [interrupt pointer prototype](../../experiments/proto/interrupt-rcu-pointers/README.md)
captured admitted instructions through `bpf_prog_get_info_by_fd`. Its saved
bytecode contained no `BPF_PROBE_MEM` or `BPF_PROBE_MEM32` load modes, even
for the component whose verifier trace allowed a scalar read through an
explicitly untrusted task pointer. That absence did not resolve how the
native load handles a fault.

The kernel's `bpf_insn_prepare_dump` changes `BPF_PROBE_MEM` loads to
ordinary `BPF_MEM` in the exported copy; it similarly normalizes
`BPF_PROBE_MEM32` accesses. This code is present both in the running image's
recorded source revision `b809cfaaf37b` and in the currently pinned source.
The syscall's dump is a readable representation, not every internal
instruction flag used by the JIT.

Keep verifier state logs, exported bytecode and native JIT bytes distinct.
Do not infer absence of fault handling from a normal load opcode in the
export. Internal instruction observation, exception-table metadata or an
actual fault control would answer that different question. This prototype
read live mapped tasks and did not exercise a fault or count exception-table
entries. Raw bytecode/JIT snapshots and verifier logs are compressed under
`results/px3-interrupt-rcu-pointers-20261010-03/`.
