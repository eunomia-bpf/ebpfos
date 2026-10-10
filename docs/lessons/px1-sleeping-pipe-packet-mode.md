# One sleeping pipe write can produce buffers with different modes

The [native KVM prototype](../../experiments/proto/sleeping-pipe-packet-mode/README.md)
changed a pipe writer's `O_DIRECT` flag while the actual Linux write slept on
its write wait queue. In 32 changed cases, the original write resumed and
created its tail buffer in the new mode. In 16 of those cases it had already
produced a full page in the old mode: one write therefore produced buffers
with different packet flags. All 64 cases, including both unchanged controls,
returned their full requested lengths.

This is a mutable-data observation, despite the write staying in exactly the
same native code and retaining exactly the same file pointer. Linux's
`anon_pipe_write` checks `file->f_flags` when creating each buffer, rather
than saving the packet flag at entry. Changing the file flag leaves existing
buffers' flags intact. Actual short reads followed the final buffer's mode:
16 seven-byte packet tails lost six bytes each on a one-byte read, while
ordinary tails kept those bytes for the next read. Every first-page byte was
verified. The reader's own mode flag was never changed.

Whole-call code versions must preserve these live object reads. Caching the
entry flag for the entire operation, assigning one mode to all bytes from
its returned count, or changing queued buffers to match current file flags
would change the observed Linux behavior. Wait resumption must retain prior
progress and permit subsequent source loads of shared state.

[Analysis and small data](../../experiments/proto/sleeping-pipe-packet-mode/analysis.md)
cover `results/px1-sleeping-pipe-packet-mode-20261010a/`, with the adjacent
18,317-byte CSV and retained compressed raw. This bounded native experiment
does not show component replacement, code retirement, BTF migration or eBPF
admission. The native flag-changing syscall's 910–2510 ns is not a component
switch latency.
