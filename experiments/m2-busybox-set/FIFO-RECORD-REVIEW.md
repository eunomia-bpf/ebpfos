# FIFO record and backing-extent review — 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

**98/21,462 configured-image functions confirmed closure-complete (0.4566%),
in checked private caller contexts.** Six new roots are `__kfifo_in_r`,
`__kfifo_out_r`, `__kfifo_out_peek_r`, `__kfifo_len_r`, `__kfifo_skip_r`
and their shared compiled `kfifo_out_copy_r`. The constructor is repeated.
A distinct tighter byte-FIFO selection repeats four previously admitted
roots. Totals:52 selections/81,984 separate native/BPF pairs/zero differences.
These six new roots are outside the BusyBox trace. Complete subsystem,
concurrent migration-and-back and two-view KVM tests remain zero.

Frozen U commits767bb03b and31cbc5ac provide the unchanged selected Linux
bodies from the saved canonical IR/BTF. The C++ LLVM pipeline, committed
drivers and generated type declarations replay source, closure, final and
native-oracle IR, generated header and the entire ELF byte-for-byte. Shared
uncommitted source edits are excluded by the recorded frozen sources and a
VFS overlay. The constructor has51 ordinary inlined source instructions;
debug scopes alone earn no credit: the full replay connects those instructions
to the source extraction and the loaded object. Every other record root,
including the shared copy helper, remains in the same admitted program.

| Selection | Private backing | Stock analyzed instructions | Max / total / peak states | New roots |
| --- | ---: | ---: | --- | ---: |
| Byte FIFO, capacities8/16, byte elements | 32 bytes | 25,093 | 7 / 943 / 189 | 0 |
| Record FIFO, capacities8/16, headers1/2 bytes | 64 bytes | 39,939 | 9 / 1,328 / 282 | 6 |

Both exact objects pass fresh four-vCPU KVM admission on canonical Linux
`2d3e88d9f`, image hash`b068d04e…`, stock verifier hash`54413fe4…`, unchanged
1,000,000-instruction limit. Differential execution is the recorded separate
four-vCPU native/BPF runs on U's identified Linux7.1.8+#9 image
`171cf5a0b3e34cb7e5f766e4cd75a52ccdf3b009f71593361bad1c177ab100ca`;
no new differential execution on the canonical image is claimed here.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [Saved FIFO analysis and CSV](../../archive/history/data/m2-fifo-record-round-20261007.tar.gz.md).

[Full technical record and rounds](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#fifo-record-review).
