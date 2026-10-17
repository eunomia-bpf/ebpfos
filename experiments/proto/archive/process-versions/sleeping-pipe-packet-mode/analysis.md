# Native file flags across an entered sleeping write

The execution is `results/px1-sleeping-pipe-packet-mode-20261010a/`. Its adjacent
[measurements.csv](measurements.csv) contains every case's inputs, native
buffer snapshots, returned counts, reader observations and timestamps, plus
client, module and derived-total records: 67 records, 18,317 bytes. The first
host build and the first KVM execution passed; there is no omitted attempt.

## What ran

The unchanged [small runner](../../runtime/rcu-function-switch/run.py) built
[probe.c](probe.c) against `.build/kvm-test-kernel-x86_64`, built
[client.cpp](client.cpp) as a static C++17 program, and booted the existing
`arch/x86/boot/bzImage` directly with QEMU `-enable-kvm -cpu host -smp 4 -m 512`.
No kernel source or image was modified or copied, and no canonical IR or BTF
was used. The module is solely native diagnostic code under this prototype.

Guest identity: `Linux 7.1.8-00269-gb809cfaaf37b-dirty`, build `#63 SMP
PREEMPT_DYNAMIC Sat Oct 3 23:25:12 UTC 2026`. Native module and client compilers:
GCC/G++ `13.3.0` (`Ubuntu 13.3.0-6ubuntu2~24.04.1`); linker GNU ld `2.42`.
QEMU: `8.2.2`, Debian `1:8.2.2+ds-0ubuntu1.18`. These are native identities;
no BPF compiler, verifier or JIT is exercised by this experiment.

The serial log records switching to `kvm-clock` at 1.418398 s, a clocksource
watchdog timeout on CPU 1 at 2.248415 s, and loading the out-of-tree module
at 3.060143 s. There is no later clocksource switch, `WARNING:`, `Oops:` or
`kernel BUG`. Native module taint is retained. Timings describe this guest's
samples, including scheduling variation; they are not bounds.

The client creates a fresh pipe per case, requests exactly 4096-byte capacity,
and keeps the writer blocking. Only the reader becomes nonblocking. The
reader's `O_DIRECT` flag stays at its initial value throughout the case. The
native write holds a reference to the same writer file supplied by the client;
`fcntl` changes that file's flags, not its descriptor or operations table.

For **zero progress**, the client prefills one full page of `#` bytes, then
starts the one/seven-byte target write. For **partial progress**, the pipe
starts empty and one target write requests 4096 `Q` bytes followed by `A` or
`ABCDEFG`. That write fills the first page and sleeps before its tail.

Before proceeding, the module observes exactly one entry in the actual
`pipe->wr_wait` queue, `TASK_INTERRUPTIBLE` (state 1), and `on_cpu=0` for the
writer. It snapshots the first buffer under the actual pipe mutex. After the
3/20 ms hold, the client performs `F_SETFL`, and the module checks that the
writer is still asleep and the first buffer is unchanged. The client reads
and verifies all 4096 first-page bytes, then joins the original native write
through its completion and `kthread_stop_put`. No signal, cancellation or
entry restart occurs in successful cases. A failed client's cleanup can
signal the diagnostic writer, but that path was not executed here.

The module then records the tail buffer's actual flags. The client reads one
byte, attempts another read, and compares the resulting history. The module
releases its file references; closing the client writer yields actual EOF in
all 64 cases. A separate short-read check therefore distinguishes a packet
buffer from an ordinary buffer through observable Linux behavior, alongside
the native buffer snapshot.

## Results

| First-page progress | Initial mode | Final mode | Cases | First-page flags | Tail flags | Mixed modes in one target write |
|---|---|---|---:|---:|---:|---:|
| None | ordinary | ordinary | 8 | 16 | 16 | 0 |
| None | ordinary | packet | 8 | 16 | 8 | 0 |
| None | packet | ordinary | 8 | 8 | 16 | 0 |
| None | packet | packet | 8 | 8 | 8 | 0 |
| One page | ordinary | ordinary | 8 | 16 | 16 | 0 |
| One page | ordinary | packet | 8 | 16 | 8 | 8 |
| One page | packet | ordinary | 8 | 8 | 16 | 8 |
| One page | packet | packet | 8 | 8 | 8 | 0 |

Flags are Linux's `PIPE_BUF_FLAG_PACKET=8` and
`PIPE_BUF_FLAG_CAN_MERGE=16`. Every snapshot has exactly one buffer: 4096
bytes before/after the flag change, then the requested one/seven-byte tail
once the original write has returned. A prefilled page is a separate write;
only the partial-progress cases demonstrate different buffers from the same
write. Both directions of change produced eight such cases each.

All 64 native write return values equal their requested sizes. The target
writes produced 131,328 bytes, including 32 first pages. The separate
prefill writes produced another 131,072 bytes. All 262,144 first-page bytes
matched their expected values, with zero recorded page errors. The tails
total 256 written bytes. The client received 160 tail bytes; 16 seven-byte
packet tails discarded six bytes each on the one-byte read, totaling 96
bytes. Ordinary seven-byte tails returned `A` followed by `BCDEFG`; packet
seven-byte tails returned `A` then `EAGAIN`. All one-byte tails returned `A`
then `EAGAIN`. These outcomes followed the **final buffer's** mode, even when
the unchanged reader flag differed from it. All wait queues were empty after
joining, and every case reached EOF.

For example, row 28 changes an ordinary partially completed 4103-byte write
to packet mode. Its unchanged first page has flags 16; the tail has flags 8;
the short read returns `A`, and the next read reports `EAGAIN`, losing
`BCDEFG`. Row 44 changes the reverse direction: its first page has flags 8,
but the seven-byte tail has flags 16, and the second read returns `BCDEFG`.
Both writes return 4103. The corresponding unchanged controls are rows 12
and 60. These observations establish that queued buffer flags preserve old
decisions, while subsequent allocations use the current file flag.

## Measured time

All times below come directly from CSV timestamps. The flag-update syscall
range in 32 changed cases is **910–2510 ns**; the 32 unchanged `F_SETFL`
controls are **690–2700 ns**. The client clock brackets only the native
`fcntl` syscall, excluding the prior `F_GETFL`, snapshot ioctls and page
read. It is not a component publication, migration or retirement measurement.

| Target progress before sleep | Requested hold | Whole native write, ms | Observed parked interval, ms | Page-read start to write return, ms |
|---|---:|---:|---:|---:|
| None | 3 ms | 3.21740–7.55768 | 3.09645–5.22803 | 0.05214–3.90647 |
| None | 20 ms | 20.30568–23.46624 | 20.13570–23.26929 | 0.06023–2.64537 |
| One page | 3 ms | 3.23772–7.95901 | 3.10782–6.50712 | 0.05504–4.72933 |
| One page | 20 ms | 20.28336–25.84294 | 20.12276–25.64697 | 0.05715–3.81379 |

Each row covers 16 cases. Whole write time is native `kernel_write` entry to
return, including first-page allocation/copy where applicable, waiting,
deliberate hold, control handoffs and rescheduling. The observed parked
interval runs from the module's first sleeping snapshot to its snapshot after
`F_SETFL`. Resume time includes the actual page read, wakeup, scheduling and
tail allocation/copy. The writer can return before the page-read syscall
returns on another CPU; the recorded ordering asserts only that the page read
has started before the writer returns. There is no per-call replacement
instrumentation or comparison of component call overhead here.

## What it teaches and limits

In [Linux pipe source](../../../../../kernel/fs/pipe.c), `anon_pipe_write` calls
`is_packetized(filp)` when allocating each buffer, after any intervening
`wait_event_interruptible_exclusive`. In
[fcntl source](../../../../../kernel/fs/fcntl.c), `setfl` accepts `O_DIRECT` for FIFO
files and updates `filp->f_flags`. The measured buffer flags and reader
histories follow those source decisions.

A whole-call code version is compatible with live reads of shared objects.
Freezing the entry-time packet flag, migrating all queued buffers to the
current mode, or inferring a single mode from a completed write's byte count
would change the native behavior measured here. A resumed or reconstructed
call must retain its completed prefix while preserving subsequent source
loads of mutable state. The experiment does not establish safe reclamation
of old code or data, generated migration, compiled eBPF behavior, verifier
admission, or arbitrary concurrent histories. It uses one writer and one
controlled flag changer and retains native code/storage throughout.

## Raw evidence and extraction

Retained compressed raw files under the cited run are `build.log.gz`,
`console.log.gz`, `commands.json.gz`, `summary.txt.gz`, and
`compiler-qemu.txt.gz`: **19,533 bytes total**. The command and summary originals
were compressed losslessly and retained until publication; only those
uncompressed duplicates are removed after this analysis and CSV are pushed.
The console contains 64 intact, 43-field records; no fragment is removed or
reconstructed. [extract.py](extract.py) checks the actual return values,
buffer/reader observations and timestamp relationships, computes totals, and
writes the adjacent CSV. Re-extraction was compared byte for byte before
publication. No whole-image batch was run.
