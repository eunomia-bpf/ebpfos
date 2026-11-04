# Selective rollback versus a shared pipe's FIFO order

On 2026-10-10 the first build and four-vCPU KVM run completed all 96 cases.
The adjacent [measurements.csv](measurements.csv), 29,223 bytes, contains 96
case records, client/module verdicts, derived totals and two serial-reassembly
records. Raw is retained under
`results/px1-rollback-shared-pipe-drain-20261010a/`. The native C module and
C++ client run with the unchanged [small runner](../rcu-function-switch/run.py)
and existing kernel image in place. No product, kernel or verifier was changed.

## Setup

Every case creates one fresh nonblocking ordinary pipe. The module holds its
reader and writer files with `fget`, saves request fields
`{generation=1, counter=100, status=-EINPROGRESS, result=-1}`, stages generation
2 and adds its intended length to the counter. Methods 0 and 1 write one or
seven uppercase bytes with actual `kernel_write` and record success. Method
2 stages the same local changes but fails before writing, retaining its
in-progress status/result. These generation fields are diagnostic state;
no kernel code or layout is actually replaced.

A forked process writes one or five lowercase bytes with one native `write`
syscall on its inherited pipe writer. Socket messages and a real process
join enforce the chosen order: module then other writer, or other writer
then module. Both writes have returned before ABORT. No consumer has read
anything, and no producer remains active during the drain. All writes are
small, full and successful; maximum queued output is 12 bytes. There is no
capacity blocking, partial successful write or EPIPE.

ABORT injects EIO and returns that actual ioctl error. Method 0 performs
`kernel_read` until EAGAIN, recording every discarded byte. Method 1 performs
one `kernel_read` limited to the module's recorded write length. Method 2
does no read. Every method restores the exact saved four-field tuple. No retry
runs, so any surviving uppercase bytes are from the abandoned initial write.

Before and after rollback, the module snapshots native pipe buffer occupancy
and byte lengths under the pipe mutex. It records the first buffer's flags
before the drain. Packed discarded bytes are exported as two 64-bit words;
the CSV decodes that actual sequence rather than deriving it from lengths.
FINISH releases the held files, the client closes its writer, and then it
reads the complete remainder through actual EOF. The other process has closed
its writer and exited before rollback. All 96 process exits are zero.

Three methods × two orders × lengths 1/7 for the module × lengths 1/5 for
the other writer × ascending/descending byte patterns × two repeats give 96
cases, 16 per method/order. Uppercase and lowercase distinguish the producers'
bytes in both patterns without adding a product tag or changing pipe behavior.

## What the receiver observed

The intended rollback outcome is the other writer's exact original payload.
Matched pre-write controls actually execute that outcome for every order,
length pair, pattern and repeat.

| Method | Write order | Cases | Discarded bytes | Received bytes | Differing histories | Other bytes lost | Module bytes leaked |
|---|---|---:|---:|---:|---:|---:|---:|
| Full drain | Module first | 16 | 112 | 0 | 16 | 48 | 0 |
| Full drain | Other first | 16 | 112 | 0 | 16 | 48 | 0 |
| Count-limited drain | Module first | 16 | 64 | 48 | 0 | 0 | 0 |
| Count-limited drain | Other first | 16 | 64 | 48 | 16 | 32 | 32 |
| Fail before module write | Nominal module first | 16 | 0 | 48 | 0 | 0 | 0 |
| Fail before module write | Other first | 16 | 0 | 48 | 0 | 0 | 0 |

Full draining removes both writes in all 32 cases, including 96 bytes whose
producer completed successfully and was not being rolled back. Limiting the
read to the failed write's byte count works only when that write occupies
the stream prefix. All 16 reversed-order cases remove some or all of the
other producer's prefix and leave abandoned module output instead.

Every reversed-order count-limited result still has the expected other-writer
length. For example, CSV case 60 has queued `klmnoABCDEFG`: the seven-byte
drain removes `klmnoAB`, leaving `CDEFG`. The surviving five-byte length
matches the control's `klmno`, but every byte is from the wrong producer.
Even equal one-byte writes expose the issue: a leading lowercase byte is
removed and the uppercase byte remains. This is not a partial-I/O failure.

All 96 local restores succeed, all 96 ABORT calls report EIO, and both actual
writes report their full lengths in all 64 two-write cases. Yet 48 receiver
histories differ from their controls. Original module writes produced 256
bytes and other writers produced 288. Drains removed 352; the receiver saw
192. Across the matrix, 128 unrelated bytes were lost and 32 abandoned module
bytes leaked. The CSV retains exact received, discarded and control strings,
alongside byte counts and classifications by the fixture's disjoint patterns.

## Actual native buffer sharing and timings

All 64 two-write cases have one native pipe buffer containing the total of
both writes; all 32 controls also have one buffer containing only the other
write. Every initial buffer has flags 16 (`PIPE_BUF_FLAG_CAN_MERGE`). Full
drains leave zero slots; count-limited drains leave one slot containing the
other-writer length even when its contents are wrong. All controls retain
their one original buffer. A native buffer is therefore not an ownership
boundary for these ordinary writes from different processes.

The [native implementation](../../../../../kernel/fs/pipe.c) merges small writes
into a previous buffer when its merge flag permits and page capacity remains.
Pipe reads consume the stream from its tail and update offset/length. Neither
a producer's remembered byte count nor these merged buffer boundaries selects
that producer's bytes. No separate-write or packet ownership was tested.

| Method | Rollback interval range |
|---|---:|
| Full drain and local restoration | 0.62–2.53 us |
| Count-limited drain and restoration | 0.39–2.01 us |
| Pre-write failure and restoration | 30–50 ns |

Native module writes ranged 0.72–165.80 us; other-process writes ranged
1.49–15.77 us. The rollback interval covers EIO injection, optional reads,
byte recording, restoration and local comparison. It excludes pipe snapshots,
ioctl entry/exit, fork/join handoffs and receiver reads. These tiny intervals
are not a compiled migration cost or a latency bound. Cold allocation, cache
state, clocks and scheduling remain in the samples; no performance ranking
is inferred from the write differences.

## Raw evidence and limits

The boot banner identifies Linux `7.1.8-00269-gb809cfaaf37b-dirty`, #63 SMP
PREEMPT_DYNAMIC, built 2026-10-03 23:25:12 UTC. Recorded tools are GCC/G++
13.3.0 (Ubuntu 13.3.0-6ubuntu2~24.04.1), GNU ld 2.42 and QEMU 8.2.2
(Debian 1:8.2.2+ds-0ubuntu1.18). The guest switched to `kvm-clock` at
1.107272 s and was tainted by the native module. A CPU 2 watchdog read timeout
at 2.643307 s is retained; no later clock switch, WARNING, Oops or kernel BUG
was logged. No clock/scheduling bound follows.

That watchdog message split row 18 between `discarded_` and `lo=23152`.
The module's final result message at 4.131643 s split row 91 between
`other_errn` and `o=0`. Initial host extraction rejected the first split;
inspection found both complete suffixes. The extractor removes only those
exact messages from its parsing view. Their fragments and indices remain
in the CSV, and the raw console is untouched. No numeric values were supplied.
This uses the existing [serial-interleaving lesson](../../../../../archive/lessons/interleaved-serial-records.md).

The retained compressed set is `build.log.gz`, `console.log.gz`,
`commands.json.gz`, `summary.txt.gz` and `compiler-qemu.txt.gz`, totaling
22,287 bytes. Commands and summary compression is verified losslessly. This
analysis and its adjacent CSV are published before any raw retirement.

The [preceding consumption prototype](../rollback-consumed-pipe/README.md)
showed that already read bytes cannot be retracted, while unread draining
worked with one writer. Here nothing has yet been consumed, but shared
unread output defeats that inverse. The pre-write control is a different
failure point, not a generic way to postpone ordinary Linux effects. The
fixture does not implement a real Linux transaction or product effect ledger.
It tests deterministic write orders, not concurrent-write races, multiple
consumers, packet pipes, partial I/O, signal restart, BTF migration, actual
publication/reclamation, eBPF compilation or verifier admission. No whole-image
batch ran. The [lesson](../../../../../archive/lessons/px1-rollback-shared-pipe-drain.md)
records this shared-state rollback limit under design P4/P5.
