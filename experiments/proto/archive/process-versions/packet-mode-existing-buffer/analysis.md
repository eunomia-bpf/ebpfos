# Queued pipe buffers outlive a change to the writer's mode

This execution is `results/px1-packet-mode-existing-buffer-20261010a/`.
[measurements.csv](measurements.csv), adjacent to this analysis, contains 96
cases, client/module/derived totals and two console-reassembly records:
101 records, 28,995 bytes. The first host build and first KVM execution passed.
All newly created raw output is covered by this analysis and CSV.

## What ran

The unchanged [small KVM runner](../../runtime/rcu-function-switch/run.py) built
[probe.c](probe.c) as a native module against
`.build/kvm-test-kernel-x86_64` and [client.cpp](client.cpp) as a static C++17
program. It booted the existing `arch/x86/boot/bzImage` directly with
QEMU `-enable-kvm -cpu host -smp 4 -m 512`. Neither kernel source nor image was
modified or copied. No canonical IR or BTF was copied or used. The source
lives only in this prototype; product code is untouched.

The guest identifies itself as `Linux 7.1.8-00269-gb809cfaaf37b-dirty`, build
`#63 SMP PREEMPT_DYNAMIC Sat Oct 3 23:25:12 UTC 2026`. Module and client
compilers are GCC/G++ `13.3.0` (`Ubuntu 13.3.0-6ubuntu2~24.04.1`), with GNU ld
`2.42`; QEMU is `8.2.2` (Debian `1:8.2.2+ds-0ubuntu1.18`). No BPF compiler,
verifier or JIT is exercised.

The serial log records switching to `kvm-clock` at 0.701732 s, native module
taint at 1.223842 s, and a clocksource watchdog timeout on CPU 3 at 2.374722 s.
No later clocksource switch, `WARNING:`, `Oops:` or `kernel BUG` appears.
All timing samples, including the largest outlier, are retained. They are
measurements of this guest, not bounds.

Each case creates a fresh blocking pipe with exactly 8192-byte capacity.
The initial writer mode is ordinary or packet (`O_DIRECT`). The client writes
one, seven or 4096 `#` bytes, and the module snapshots the actual buffers.
The client then sets the writer's final mode through `F_SETFL` on the same
open file and writes one/seven target bytes (`A`/`ABCDEFG`). A second snapshot
records lengths and flags. There is room for both writes; neither needs to wait for pipe capacity, and
the client does not restart them.
The reader's mode flag stays at its initial value throughout the case.

The module holds a reader file reference only during each snapshot ioctl,
and locks the actual pipe mutex while inspecting its buffers. After the
second snapshot, the client closes the writer, issues one read requesting
one or 8192 bytes, snapshots the remaining queue, then drains it with
8192-byte reads until actual EOF. The fourth snapshot verifies an empty pipe.
Both unchanged combinations, both change directions, all three seed sizes,
both target sizes, both read sizes and two repetitions give 96 cases and 384
native snapshots. Returned strings are compared in full with expected byte
histories; the CSV retains counts, seed-character counts and every returned
target byte. Repeated seed bytes do not require a large byte dump.

## Buffer and read results

| Initial writer mode | Final writer mode | Seed size | Cases | Buffers after both writes | First flags | Second flags |
|---|---|---|---:|---:|---:|---:|
| ordinary | ordinary | 1 or 7 | 16 | 1 | 16 | absent |
| ordinary | ordinary | 4096 | 8 | 2 | 16 | 16 |
| ordinary | packet | 1 or 7 | 16 | 1 | 16 | absent |
| ordinary | packet | 4096 | 8 | 2 | 16 | 8 |
| packet | ordinary | 1 or 7 | 16 | 2 | 8 | 16 |
| packet | ordinary | 4096 | 8 | 2 | 8 | 16 |
| packet | packet | 1 or 7 | 16 | 2 | 8 | 8 |
| packet | packet | 4096 | 8 | 2 | 8 | 8 |

Flags are Linux's `PIPE_BUF_FLAG_PACKET=8` and
`PIPE_BUF_FLAG_CAN_MERGE=16`. The first buffer keeps its initial flags in all
96 cases. There are 32 merged cases, including **all 16 ordinary-to-packet
changes with space in the existing buffer**. A full-page seed makes merging
impossible and produces a second buffer with the current writer mode. An
existing packet buffer cannot merge, so all 24 packet-to-ordinary changes
produce a separate ordinary buffer. There are 32 cases with differently
flagged buffers in the same pipe. A changed writer flag therefore neither
reclassifies the seed buffer nor guarantees that the next small write becomes
a packet.

For example, row 30 changes to packet mode after a one-byte seed and writes
`ABCDEFG`. The writer's current packet flag is set, but the queue is one
eight-byte ordinary buffer. An 8192-byte read returns `#ABCDEFG`, spanning both
writes. Row 46 has a full-page seed: it allocates a separate seven-byte packet
buffer, yet the large read still returns all 4103 bytes, consuming the old
ordinary page before reaching the packet. A new packet buffer does not cause
the preceding ordinary buffer to become a separate read result.

Row 62 changes to ordinary mode after a seven-byte packet seed. The queue
contains a seven-byte packet followed by a seven-byte ordinary buffer. The
large read returns only the seed, then the next read returns `ABCDEFG`.
Disabling packet mode does not remove the queued packet boundary. These
reader outcomes follow buffer flags while the reader's own file flag remains
unchanged.

Across all 96 cases, writes produced **131,712 bytes**: 131,328 seed bytes and
384 target bytes. Reads returned **98,904 bytes**, including every target byte
in the correct order. One-byte first reads of old packets discarded **32,808
seed bytes**: 48 bytes in eight seven-byte seed cases and 32,760 bytes in
eight full-page seed cases. The snapshot difference independently records
bytes removed by the first read; subtracting its return count matches the
reported discarded seed count in every case. Ordinary seed buffers discard
no data, including after changing the writer to packet mode. Every complete
returned history comparison passed, all 96 pipes reached EOF, and the module
reported 384 snapshots and 96 empty final queues.

## Native timings

The client brackets each actual syscall with `CLOCK_MONOTONIC`. The
flag-changing syscall took **290–740 ns** in 48 changed cases; unchanged
`F_SETFL` controls took **290–680 ns** in 48 cases. These ranges exclude
`F_GETFL`, diagnostic snapshots, draining and descriptor closing. They measure
a native flag update, not component publication, grace-period detection,
migration or retirement.

| Initial mode | Final mode | Seed shape | Cases | Target write, ns |
|---|---|---|---:|---:|
| ordinary | ordinary | room in page | 16 | 380–1970 |
| ordinary | ordinary | full page | 8 | 500–690 |
| ordinary | packet | room in page | 16 | 380–670 |
| ordinary | packet | full page | 8 | 510–900 |
| packet | ordinary | short packet | 16 | 490–1280 |
| packet | ordinary | full-page packet | 8 | 510–920 |
| packet | packet | short packet | 16 | 480–1420 |
| packet | packet | full-page packet | 8 | 730–29420 |

The final row includes the 29,420 ns sample at index 95. These are syscall
elapsed times with allocation, copying and guest scheduling, without an
ordinary-call benchmark or a claimed replacement overhead. Two repetitions
and serial output are sufficient for the semantic question, not a throughput
or code-quality comparison.

## What it teaches and limits

[Linux's `anon_pipe_write`](../../../../../kernel/fs/pipe.c) first attempts to merge
the short write into the previous buffer by checking that buffer's
`PIPE_BUF_FLAG_CAN_MERGE` and remaining page capacity. It consults the current
`file->f_flags` through `is_packetized` only when it allocates a new buffer.
`anon_pipe_read` follows each buffer's packet flag. The observations match
these distinct decisions, rather than a single current mode for all bytes.

Queued state includes decisions already embodied in buffer flags. Preserving
current file flags while omitting or recomputing old buffer flags can change
later writes and reads. A component migration or restarted wait must preserve
that semantic history along with bytes and progress. The experiment studies
one native pipe with sequential operations; it does not demonstrate code
replacement, safe retirement, BTF migration, per-process kernel views,
compiled eBPF execution, verifier admission or general concurrent histories.

## Raw output and extraction

The cited run retains five compressed files: `build.log.gz`, `console.log.gz`,
`commands.json.gz`, `summary.txt.gz`, and `compiler-qemu.txt.gz`, totaling
**23,572 bytes**. Command and summary originals were compressed losslessly;
only those uncompressed duplicates are removed after this analysis and CSV
are pushed. The compressed console is unchanged.

Two kernel messages split intact records. At row 6, the mouse message at
1.377557 s appears between `em` and `pty_slots=0`. At row 52, the CPU 3
watchdog message at 2.374722 s appears after `request=1 ` and before
`writer_mode=0`. [extract.py](extract.py) removes only those exact insertions
from its parsing view and commits their text and row indices as separate CSV
records. It supplies no missing field or number. The resulting 96 records
have all 50 raw fields, plus calculated merge and byte-accounting fields.
Re-extraction matched the published CSV byte for byte. No guest rerun or
whole-image batch was needed.
