# One sleeping pipe write can produce buffers with different modes

A whole-call code version does not freeze the mutable objects the call reads. Caching packet mode at write entry would change Linux's behavior after a wait even if the code and file pointer remain the same. [Sleeping-write analysis](../../experiments/proto/archive/process-versions/sleeping-pipe-packet-mode/analysis.md).

## What happened

On 2026-10-10 [b89d4e32b](https://github.com/eunomia-bpf/ebpfos/commit/b89d4e32b) published
the [native KVM prototype](../../experiments/proto/archive/process-versions/sleeping-pipe-packet-mode/README.md), which
changed a pipe writer's `O_DIRECT` flag while the actual Linux write slept on
its write wait queue. In 32 changed cases, the original write resumed and
created its tail buffer in the new mode. In 16 of those cases it had already
produced a full page in the old mode: one write therefore produced buffers
with different packet flags. All 64 cases, including both unchanged controls,
returned their full requested lengths.

The module observes the real write queue with one `TASK_INTERRUPTIBLE`, off-CPU writer before and after the flag update. Zero-progress cases use a separate prefill; only partial-progress cases show two modes within one write. Both directions and unchanged controls cover one/seven-byte tails, 3/20 ms holds and two repetitions. Linux #63, GCC/G++ 13.3.0, GNU ld 2.42 and QEMU 8.2.2 are the actual identities; no BPF code or verifier is used. The boot watchdog timeout and native-module taint remain in the [analysis](../../experiments/proto/archive/process-versions/sleeping-pipe-packet-mode/analysis.md).

## Root cause

This is a mutable-data observation, despite the write staying in exactly the
same native code and retaining exactly the same file pointer. Linux's
`anon_pipe_write` checks `file->f_flags` when creating each buffer, rather
than saving the packet flag at entry. Changing the file flag leaves existing
buffers' flags intact. Actual short reads followed the final buffer's mode:
16 seven-byte packet tails lost six bytes each on a one-byte read, while
ordinary tails kept those bytes for the next read. Every first-page byte was
verified. The reader's own mode flag was never changed.

Row 28's ordinary-to-packet 4,103-byte write keeps first-page flags 16 and gives the tail flags 8; the short read discards `BCDEFG`. Row 44 reverses the mode, retains first-page flags 8 and reads those six tail bytes subsequently. Both writes return 4,103. The buffer preserves a previous decision while its source file remains mutable; return count does not assign one mode to all bytes. [Actual rows, native source and controls](../../experiments/proto/archive/process-versions/sleeping-pipe-packet-mode/analysis.md).

## Options and trade-offs

Reloading the source file flag at each allocation preserves the observed Linux behavior and fits [Design P4/P5 Safety](../../docs/design.md), with the source's synchronization and per-buffer state. Snapshotting one flag at entry simplifies reconstruction but is incompatible with the changed-mode observations. Updating queued buffers to current mode would also change already-produced output; the measured old buffer retains its decision. Serializing all flag changes until writes complete could simplify a runtime protocol but changes when native operations can take effect and is not a tested source-equivalent option. Restarting from zero risks replaying the completed prefix. These latter alternatives are inferred design costs, not implemented variants. No stock-verifier check, migration policy or performance gain follows from this native data experiment.

## Decision and rule location

Whole-call code versions must preserve these live object reads. Caching the
entry flag for the entire operation, assigning one mode to all bytes from
its returned count, or changing queued buffers to match current file flags
would change the observed Linux behavior. Wait resumption must retain prior
progress and permit subsequent source loads of shared state.

[Analysis and small data](../../experiments/proto/archive/process-versions/sleeping-pipe-packet-mode/analysis.md)
cover `results/px1-sleeping-pipe-packet-mode-20261010a/`, with the adjacent
18,317-byte CSV and retained compressed raw. This bounded native experiment
does not show component replacement, code retirement, BTF migration or eBPF
admission. The native flag-changing syscall's 910–2510 ns is not a component
switch latency.

[Design P4 and restartable waits](../../docs/design.md) own faithful object reads and preserved progress; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns evidence scope. The prototype retains one writer, one flag changer and unchanged native code/storage. It establishes no old-code reclamation, arbitrary concurrent history, restart reconstruction or product policy. [Recorded source decisions and limits](../../experiments/proto/archive/process-versions/sleeping-pipe-packet-mode/analysis.md).

## Notice it early

Park a real operation after zero and partial progress, observe its actual wait queue, change shared state, then resume the original call. Compare old and newly allocated buffer fields and exact read history, rather than only final file flags or returned counts. Keep code identity, file identity and mutable data state separate. [Controlled fixture](../../experiments/proto/archive/process-versions/sleeping-pipe-packet-mode/README.md).

## Related lessons

[Sleeping pipe views](px1-sleeping-pipe-views.md), [packet-read queue effects](px1-packet-pipe-read-removes-more-than-return.md), [live mutable table loads](mutable-table-loads-stay-live.md), [in-flight file binding](px1-pipe-inflight-fd-rebind.md).
