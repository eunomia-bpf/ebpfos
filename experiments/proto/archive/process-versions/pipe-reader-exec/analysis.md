# Blocked reader and file lifetime across sibling exec

Raw is [`results/px1-pipe-reader-exec-20261010a/`](../../../../../results/px1-pipe-reader-exec-20261010a).
The complete `console.log.gz` supplies the [adjacent CSV](measurements.csv):
24 cases, 52 columns, 3,904 bytes. Each row repeats eleven `run_*` module totals;
these are one run's counts and must not be summed across rows. `extract.py`
parses observed fields and totals, checking the descriptor, wait and data
verdicts. Rows were intact; no fragment repair or inferred cells were needed.

## Setup and identities

The existing native diagnostic kernel image was read in place using KVM,
four vCPUs, `-cpu host` and 512 MiB. Guest identity was Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, #63 SMP PREEMPT_DYNAMIC,
built October 3 2026 23:25:12 UTC with GCC Ubuntu
`13.3.0-6ubuntu2~24.04.1` and GNU ld 2.42. Host GCC/G++ were 13.3.0 of the same
package; QEMU was 8.2.2 (`Debian 1:8.2.2+ds-0ubuntu1.18`). The module uses the
existing kernel build; client is static C++17. `commands.json` records the
invocation; `compiler-qemu.txt.gz` retains actual tool output. The successful
`make -s` build log decompresses to an empty stream.

The module reuses the preceding exit prototype's bounded 64-byte ring/linear
objects, distinct layouts and methods, wait diagnostics and reader-release
observations. Task names select creation only. They are diagnostic selectors,
not implemented kernel views. The parent creates one object, forks from a
single-threaded process, drops its reader alias, and keeps only its writer
endpoint for inspection. Child closes its writer and control descriptor,
sets the reader's `FD_CLOEXEC` flag to the selected policy, and starts a reader
thread with the opposite task selector.

Before exec, parent observes one read entry, one active read body, one waiter,
an active wait queue and `/proc/<reader-tid>/stat` state `S`. Child main then
calls `execve("/client", ...)`, loading the same executable into a new program
image and selecting its after-exec branch. Ordinary report/command pipes stay
open across exec. The old worker would report a distinct unexpected stage if
its read returned to user space; the parent checks stage order and final pipe
EOF without an extra message. No object data is written until after exec.

The new image sets the opposite task selector and reports `F_GETFD` and any
surviving object's identity. Parent inspects the writer and confirms the old
worker's `/proc` entry is gone. For a surviving reader, parent releases the
new image to enter a separate read, observes the second wait, then writes
32 uniquely tagged bytes. New image checks the payload and old layout identity,
closes the reader and reports completion. Parent inspects final reader release,
allows the child to exit, reaps it, and closes the writer. There are six repeats
per layout/flag combination.

## Results

All 24 original reads recorded one interrupted wait with internal return
`-512` (`-ERESTARTSYS`). At image readiness there was one read entry, zero
active bodies, zero waiters and no registered wait entry. The old reader TID
was absent; the executing TID was the child's original main TID/PID. No old
read completion was reported.

In all twelve cases with the flag cleared, `F_GETFD` returned zero, reader-file
presence remained one, and ioctl reported the original object layout. The new
image's separate read entered the original method, registered a fresh wait,
and returned 32 matching bytes. All 384 transferred bytes were compared without
mismatch. Reader close then released the endpoint. In all twelve close-on-exec
cases, `F_GETFD` returned -1 with errno 9 (`EBADF`) and reader-file presence was
already zero; no second read was called. Their zero `bytes_read`, data timings,
new-wait fields and fd-view fields mean that operation was absent, not an EOF
return or a zero-time read. Each final reader release observed zero active read
bodies, waiters and registered wait entries.

| Object | Close-on-exec | Trigger to image, ms | Write to read return, us | Reader close, us |
|---|---|---:|---:|---:|
| Ring | cleared | 0.920–2.163 | 39.530–46.570 | 3.170–3.950 |
| Ring | set | 0.817–1.319 | not called | not called |
| Linear | cleared | 0.772–1.099 | 39.820–128.000 | 3.120–10.220 |
| Linear | set | 0.813–1.403 | not called | not called |

Times use guest `CLOCK_MONOTONIC`. Trigger to image readiness includes command
delivery, exec's sibling cleanup and loading, static client startup, selector
setting and descriptor/object checks before the readiness timestamp. It is
not an isolated exec syscall or switching cost. Write-to-return includes the
write and reader wakeup; `read_ns` spans the separate blocked read, including
parent coordination with a 1 ms polling interval. Those reads took
1.034–4.161 ms. Reader close times measure the close call, with release observed
by the following parent ioctl. Case 0's 2.163 ms readiness, case 13's 128 us
wakeup and 10.220 us close, and case 15's 4.161 ms blocked read remain in the
CSV; their causes were not measured. `statistics.json.gz` retains group ranges.

Module totals: created=24, freed=24, live=0, wrong_layout=0, reads=12,
writes=12, sleeping_reads=12, entries=36, interrupted_waits=24,
reader_releases=24, dirty_releases=0. Successful reads and sleeping reads count
only data/EOF returns, excluding the 24 interrupted original reads. Client,
shell and module unload succeeded. Guest selected `kvm-clock` and, before
module loading, detected an unstable tracing clock and switched tracing's
default clock to `global`. The ordinary out-of-tree module taint appeared.
There was no `WARNING:`, Oops, kernel BUG or probe failure. No measured causal
link connects the tracing diagnostic to timing outliers.

## What it teaches and limits

Successful exec removes sibling execution while allowing an existing file to
survive according to descriptor flags. That surviving file retains its original
operations, layout and wait queue even under the opposite diagnostic selector
in a new user program image. Only its final release, followed here by writer
release, ends those object lifetimes.

The active-body counter is decremented just before C return; it alone is not
a stack-quiescence proof. Successful exec, native VFS references, release
observations and final module unload supply additional lifetime evidence here.
Parent's writer keeps the allocation alive throughout inspection. `readers`
counts reader-endpoint presence until final release, not descriptor count or
all kernel references. Native `.owner` references keep the module mapped.

This bounded diagnostic executes no eBPF and does not replace code, implement
kernel views, measure compiled-code reclamation or establish global quiescence.
It covers successful exec by the group leader and interruptible device reads;
failed exec and uninterruptible waits remain separate questions. Raw console,
summary, build log, versions and statistics remain compressed and untracked.
Temporary module build, client and initramfs were removed. No canonical
IR/BTF/image was copied and no whole-image batch ran.
