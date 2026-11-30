# Local rollback and a separate pipe reader's retained observation

The corrected four-vCPU KVM run on 2026-10-10 completed all 72 cases. The
adjacent [measurements.csv](measurements.csv), 22,761 bytes, contains 72 case
records, client/module verdicts, derived totals, one serial-reassembly record
and the initial host build failure. It cites both retained raw directories:
`results/px1-rollback-consumed-pipe-20261010a/` and
`results/px1-rollback-consumed-pipe-20261010b/`. A native C module and C++ client
use the unchanged [small runner](../rcu-function-switch/run.py) and existing
kernel image in place. No kernel, compiler product or verifier was changed.

## What ran

Each case starts with local request fields `{generation=1, counter=100,
status=-EINPROGRESS, result=-1}`. The module saves them, stages generation 2
and advances the counter by the payload size. Methods 0 and 1 perform an
actual `kernel_write` and report success; method 2 fails before that write
and retains its in-progress result. These generation fields are diagnostic
state, not actual replacement of kernel code or a BTF layout.

The client forks a separate reader for every fresh nonblocking pipe. After
the initial ioctl returns, it tells that reader to consume none, one byte,
or the whole requested payload. The reader keeps those bytes in its own
memory, reports them over a Unix sequence-packet socket, then waits for the
controller. Only after that acknowledgement does the controller issue ABORT.
This native ioctl injects EIO, restores all four saved fields, and returns
the actual syscall error while also copying the diagnostic record out.

Method 1 first drains the remaining pipe bytes with actual `kernel_read`
until EAGAIN. The module records their byte count and packs their exact byte
sequence into a 64-bit word. The reader is parked and there is only one
writer, so this drain can remove only the tested request's unread output.
Methods 0 and 2 perform no drain. After ABORT, each controller checks the
restored fields and invokes the original entry's whole-payload retry.

The module holds both pipe files with `fget` through retry and releases them
at FINISH. The parent closes its pipe descriptors, signals the reader, and
joins it after it appends the remaining stream through actual EOF. The child
closed its inherited writer before its first read. Maximum output is 14
bytes; there was no capacity block, short successful I/O or EPIPE.

The matrix is three methods × lengths 1/7 × consumption plans none/one/all
× patterns A..G/Z..T × two repeats: eight cases per method/consumption plan.
For one-byte payloads, one-byte and whole-payload consumption coincide and
are retained as separate planned controls. Method 2's 16 attempted early
reads returned EAGAIN; its eight no-read cases made no early pipe observation.

## Local restoration versus complete reader history

| Method | Early consumption plan | Cases | Early bytes retained | Unread bytes drained | Final bytes received | Histories differing from one copy |
|---|---|---:|---:|---:|---:|---:|
| 0: restore local fields | None | 8 | 0 | 0 | 64 | 8 |
| 0: restore local fields | One | 8 | 8 | 0 | 64 | 8 |
| 0: restore local fields | All | 8 | 32 | 0 | 64 | 8 |
| 1: also drain unread output | None | 8 | 0 | 32 | 32 | 0 |
| 1: also drain unread output | One | 8 | 8 | 24 | 40 | 8 |
| 1: also drain unread output | All | 8 | 32 | 0 | 64 | 8 |
| 2: fail before write | None | 8 | 0 | 0 | 32 | 0 |
| 2: fail before write | One | 8 | 0 | 0 | 32 | 0 |
| 2: fail before write | All | 8 | 0 | 0 | 32 | 0 |

Every restored tuple equals the saved state, and all 72 final tuples are
`{1, 100+length, 0, length}`. All 72 ABORT calls return EIO and all child
exits are zero. Those correct local states do not restore observed output.
Method 0 leaves the original unread suffix queued and retries the full
payload, giving two complete copies in all 24 cases regardless of how much
the reader had consumed before rollback.

Method 1 removes all remaining original bytes, but the reader's consumed
prefix remains. All eight no-consumption cases produce one copy; all 16
with consumption retain that prefix followed by the full retry payload.
For example, the seven-byte ascending payload with a one-byte early read
produces `AABCDEFG`, rather than the control's `ABCDEFG`. The drain discards
`BCDEFG` and cannot remove the earlier A from the reader's memory. With full
early consumption there are no unread bytes to drain, and the reader sees
the whole payload twice. The 24 pre-write controls all deliver one copy.

The original writes produced 192 bytes and retries 288. Drains removed 56
bytes in 36 native read calls, including one terminal EAGAIN per drain case.
Readers retained 80 early bytes across methods 0/1 and received 424 bytes
in total. Against 288 bytes for one payload per case, 40 histories differ
and 136 extra bytes repeat original output. The CSV stores exact early,
discarded and complete hexadecimal sequences, matched to actually executed
method-2 controls by length, pattern, consumption plan and repeat. No value
is reconstructed from a pass marker.

## Measured native intervals

| Method | Rollback interval range | Retry write range |
|---|---:|---:|
| Local restoration | 30–230 ns | 0.80–1.86 us |
| Unread drain plus restoration | 0.42–2.42 us | 0.27–0.71 us |
| Pre-write failure control | 30–280 ns | 1.12–126.70 us |

The rollback clock interval covers injection, the optional drain, restoring
four fields, comparison and recording. It excludes ioctls, reader/process
handoffs and final retry. Native initial writes ranged 0.90–233.44 us;
larger first-write costs remain in the CSV. Existing and newly allocated
pipe buffers differ, so these methods are not comparable write-cost
baselines. The figures measure this tiny rollback setup, not a compiled
component migration cost or latency bound.

## Failed build and serial record preservation

Attempt a stopped during the C++ client build, before QEMU launch. GCC's
fortified `read` diagnostic rejected the history append's unchecked
`sizeof(data)-size_t(bytes)` count: it reported a possible write of at least
64 bytes into a 32-byte destination under `-Werror=stringop-overflow=`.
The check after the read did not establish a bound before pointer/count
arithmetic. No runtime overflow was observed. The corrected client reads
into a fixed 32-byte temporary buffer and checks available space before
copying into the accumulated history. Compiler warnings remain enabled.
Attempt a retains `build.log.gz` and `failed-client.cpp.gz`, 3,112 bytes;
the CSV includes the observed diagnostic and zero guest cases. The separate
[buffer-bound lesson](../../../../../archive/lessons/px1-reader-history-buffer-bound.md)
records this toolchain trap.

Attempt b built and ran successfully. Its watchdog message at 3.131992 s
split row 53 immediately after `retry_end_ns=`; the intact suffix starts
with `2685442589 retry_ns=44260`. Initial host extraction rejected the split.
The extractor removes only that exact message from its parsing view, and
the CSV retains its original fragment and row index. Numeric data is never
supplied. The original console remains untouched, following the existing
[serial-interleaving lesson](../../../../../archive/lessons/interleaved-serial-records.md).

The boot banner identifies Linux `7.1.8-00269-gb809cfaaf37b-dirty`, #63 SMP
PREEMPT_DYNAMIC, built 2026-10-03 23:25:12 UTC. Recorded tools are GCC/G++
13.3.0 (Ubuntu 13.3.0-6ubuntu2~24.04.1), GNU ld 2.42 and QEMU 8.2.2
(Debian 1:8.2.2+ds-0ubuntu1.18). The guest switched to `kvm-clock` at
0.972344 s and was tainted by the native out-of-tree module. The CPU 3
watchdog read timeout is retained; no later clock switch, WARNING, Oops or
kernel BUG was logged. No clock or scheduling bound follows.

Attempt b's compressed set is `build.log.gz`, `console.log.gz`,
`commands.json.gz`, `summary.txt.gz` and `compiler-qemu.txt.gz`, 20,674 bytes.
Commands and summary compression is verified losslessly. Both directories
are cited by this analysis and the adjacent CSV before any raw retirement;
their compressed evidence remains retained.

## What it teaches and leaves open

[Native pipe reads](../../../../../kernel/fs/pipe.c) copy bytes to the reader,
advance the buffer offset, reduce its length and eventually release the
buffer. Restoring the producer's request fields does not restore that other
process's memory or its earlier observation. Draining the queue changes
only what has not yet been read. This extends
[cancellation after completed output](../../performance/work-cancel-pipe-history/README.md)
and [rollback progress](../rearming-work-rollback/analysis.md) with actual
pipe reads by another process and a measured unread-output compensation.

The pre-write control is a different failure point, not a generic method
that moves ordinary Linux writes later without changing their behavior.
Neither restoring a snapshot nor draining a pipe is claimed as a Linux
transaction. No second writer, concurrent reader during drain, partial
successful I/O, signal restart, descriptor transfer, BTF migration, actual
publication of new code, reclamation, eBPF compilation or verifier admission
is tested. The [rollback lesson](../../../../../archive/lessons/px1-rollback-consumed-pipe.md)
records the external-observation limit under design P4/P5. No whole-image
batch ran and no product rollback policy was added.
