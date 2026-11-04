# Packet mode changed during a sleeping pipe write

**Question.** Does an entered Linux pipe write keep the packet mode it had at
entry, or use changed file flags when it resumes? Can one write produce buffers
with different read behavior?

**Setup.** A native module starts one `kernel_write()` in a kernel thread on an
actual Linux pipe. A C++ guest client limits the pipe to one 4096-byte page and
observes the writer asleep on its native write wait queue. The client changes
`O_DIRECT` with `fcntl(F_SETFL)` on the same open file, drains the first page,
and joins the original write. One variant fills the pipe before the write;
the other lets the write produce its first page before sleeping. No write is
restarted. Both unchanged modes are controls. Initial/final modes, progress,
one/seven-byte tails, 3/20 ms holds and two repetitions give 64 cases in one
four-CPU KVM guest. The module observes real pipe buffers under their mutex.

**Result.** All 64 writes returned their full requested lengths. All 32 changed
cases produced their final buffer in the new mode. In 16 of these cases, one
write produced its first page in the old mode and its tail in the new mode;
the existing buffer retained its original flags. Actual reads verified every
first-page byte. A one-byte read of a seven-byte final packet discarded six
bytes, while an ordinary buffer retained them. Across all cases, 96 tail bytes
were discarded. The native flag-changing syscall took 910–2510 ns in the 32
changed cases; this is not component replacement latency. Full write times,
including deliberate holds and scheduling, were 3.21740–25.84294 ms.

**What it teaches.** Keeping a call in one code version does not freeze its
mutable objects. Linux reloads the file's packet flag when creating each new
pipe buffer, and stores that decision on the buffer. Caching the flag at entry,
or assigning every buffer the mode of the whole write, would change native
behavior. Resuming an entered call must preserve both its completed progress
and the source's subsequent reads of shared state.

**Evidence.** [Analysis](analysis.md), [small key data](measurements.csv), and
[lesson](../../../../../archive/lessons/px1-sleeping-pipe-packet-mode.md). Raw:
`results/px1-sleeping-pipe-packet-mode-20261010a/` (five compressed files,
19,533 bytes, retained). The CSV has 67 records and is 18,317 bytes. This is a
native Linux semantic experiment; it does not demonstrate compiled eBPF
replacement, migration or stock-verifier admission. No whole-image batch ran.

Reproduce from the repository root:

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/sleeping-pipe-packet-mode \
  --out results/px1-sleeping-pipe-packet-mode-new-run
python3 experiments/proto/archive/process-versions/sleeping-pipe-packet-mode/extract.py \
  --run results/px1-sleeping-pipe-packet-mode-new-run \
  --out experiments/proto/archive/process-versions/sleeping-pipe-packet-mode/new-measurements.csv
```

The existing small KVM runner uses the native kernel image in place. Its
temporary initramfs contains only BusyBox, this module and this static client.
Extractors reject incomplete records; retain and analyze any different console
interleaving before adapting the parser.

Next question: if an ordinary pipe buffer still has room, does enabling packet
mode make the next write a new packet, or can it merge into that old buffer?
