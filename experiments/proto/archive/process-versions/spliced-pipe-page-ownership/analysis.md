# Spliced pipe pages retain sharing and operations after source close

The execution is `results/px1-spliced-pipe-page-ownership-20261010a/`.
[measurements.csv](measurements.csv), adjacent to this analysis, contains all
96 cases, client/module/derived results and two console-reassembly records:
101 records, 41,952 bytes. The first host build and first KVM execution passed.
No failed attempt or newly created raw directory is omitted.

## What ran

The unchanged [small KVM runner](../../runtime/rcu-function-switch/run.py) built
[probe.c](probe.c) against `.build/kvm-test-kernel-x86_64`, compiled
[client.cpp](client.cpp) as a static C++17 program and booted the existing
`arch/x86/boot/bzImage` directly with QEMU
`-enable-kvm -cpu host -smp 4 -m 512`. No kernel source or image was modified
or copied. No canonical IR or BTF was used or copied. This native diagnostic
source remains entirely under its prototype directory; product code is
untouched.

Guest identity: `Linux 7.1.8-00269-gb809cfaaf37b-dirty`, build `#63 SMP
PREEMPT_DYNAMIC Sat Oct 3 23:25:12 UTC 2026`. Native module/client compilers:
GCC/G++ `13.3.0` (`Ubuntu 13.3.0-6ubuntu2~24.04.1`); linker GNU ld `2.42`.
QEMU is `8.2.2`, Debian `1:8.2.2+ds-0ubuntu1.18`. No BPF compiler, verifier or
JIT ran in this experiment. The configured kernel has SHMEM, MEMFD_CREATE and
TMPFS enabled.

The raw console records switching to `kvm-clock` at 0.770746 s, native module
taint at 1.261911 s and a clocksource watchdog timeout on CPU 1 at 1.425753 s.
There is no later clocksource switch, `WARNING:`, `Oops:` or `kernel BUG`.
Timing samples and the native taint are retained; sampled elapsed times are
not bounds.

## Setup and observations

Each case creates a fresh memfd populated with 4096 `#` bytes and a blocking,
ordinary pipe with 8192-byte capacity. The seed is one byte at file offset 17,
seven bytes at offset 123, or a full page at offset 0. The copy control reads
that slice into user memory and writes it to the pipe. The transfer variant
uses actual `splice(source, &offset, pipe_writer, NULL, size, 0)`. The syscall
return and updated source offset are checked. Both are followed by an actual
one/seven-byte `write()` of `A`/`ABCDEFG`. Neither transfer needs to wait for
pipe capacity, and no operation is restarted.

The first two native snapshots record the pipe after the seed and after the
target write. The module briefly looks up and references the actual source
folio with `filemap_get_folio(source->f_mapping, 0)`, compares the queued page
pointer with that folio's page, and inspects both pipe buffers under the pipe
mutex. It records offsets, lengths, flags, page-cache mapping presence,
nonnull confirm/release methods and whether both buffers share an operations
table. It drops the folio and both file references before returning. There is
no retained diagnostic source-file or page reference across snapshots.

Mutation cases then change the first selected source byte to `@` using
`pwrite`. A complete 4096-byte `pread` verifies that the source is otherwise
unchanged, including after the target pipe write. Close cases close the last
source descriptor before the next snapshot. In that snapshot, source-page
comparison is unavailable and logged as -1; the pipe's mapping and stored
methods remain directly observable. Open-source controls continue to compare
against the source page.

The client closes the pipe writer, reads exactly one byte, snapshots the
remaining queue, and drains with 8192-byte reads to actual EOF. The final
native snapshot verifies the empty queue. A full comparison checks the
remaining seed bytes followed by the complete target string. The CSV's target
hex is derived from the known string after this full-history comparison;
seed counts and the actual first byte are retained separately. It does not
store repeated 4096-byte seed dumps.

Two methods, three seed sizes, two tail sizes, mutation/no mutation,
source close/source open and two repetitions give **96 cases and 480 native
snapshots**. The reader and writer never have packet mode enabled.

## Results

| Seed method | Seed size | Cases | First buffer flags | First page equals source | Buffers after tail write | Same operations table on both buffers |
|---|---|---:|---:|---:|---:|---|
| copy/write | 1 byte | 16 | 16 | no | 1 | one buffer |
| copy/write | 7 bytes | 16 | 16 | no | 1 | one buffer |
| copy/write | 4096 bytes | 16 | 16 | no | 2 | yes |
| file splice | 1 byte | 16 | 0 | yes | 2 | no |
| file splice | 7 bytes | 16 | 0 | yes | 2 | no |
| file splice | 4096 bytes | 16 | 0 | yes | 2 | no |

All 48 spliced seeds share the actual source page and retain their selected
file offset in the pipe buffer. Flags 0 mean these buffers are neither packet
buffers nor mergeable buffers. All later target writes therefore allocate a
separate anonymous buffer with `PIPE_BUF_FLAG_CAN_MERGE=16`, even when the
seed uses only one byte of its page. Copy seeds are private anonymous pipe
pages with flags 16 and offset 0; all 32 short-seed controls merge with their
target write. Full-page copy controls cannot merge and allocate a second
buffer with the same anonymous operations table.

Every spliced first buffer has a nonnull confirm method and release method;
ordinary copied buffers have a release method and no confirm method in this
fixture. The spliced seed and later anonymous target use different operations
tables in all 48 cases. These observations distinguish the two selected
paths; they are not a general classification rule for arbitrary pipe buffers.

All 24 mutated spliced sources return `@` as the pipe's first byte, including
12 cases that closed the source before reading. All 24 mutated copy controls
still return the original `#`. The page pointer match and this visible change
independently show that the spliced queue retains shared storage, rather than
an independent byte snapshot. Nonmutated controls all return `#`.

In all 24 spliced close cases, the first page's cache mapping changes from
present to absent. Its offset, length, flags, confirm method and release
method remain present in the queue until consumption. Every queued byte is
still readable after source close. In 24 open-source splice controls, the
mapping remains present. All 48 copied buffers have no file cache mapping in
either control. No extra module reference hides the source close.

For example, row 54 splices one byte at offset 17, appends `A`, changes the
source byte to `@`, then closes the source. Its first buffer has flags 0,
source-page match 1 before close, and confirm/release methods. After close,
its mapping is absent but both methods remain. The first pipe read returns
`@`; after that buffer is consumed the remaining queue is the ordinary `A`
buffer with flags 16 and no confirm method. Row 6 is the copy control with
the same inputs: the target merges into a flags-16 buffer, the source mutation
does not affect it, and the first read returns `#`.

All transfers return their requested sizes. Reads return **131,712 queued
bytes**, comprising 131,328 seed bytes and all 384 target bytes. Source
mutation changes 24 of those returned seed bytes but discards none. The
snapshot difference before/after the first read equals the one-byte return in
every case. Every full byte-history comparison passes, all source-file
comparisons pass, each drain completes in one positive read, and all 96 pipes
reach EOF and an empty final queue.

## Native elapsed time

The client brackets actual syscalls with `CLOCK_MONOTONIC`. Source population,
copy-control `pread`, native snapshots, full-source verification and byte
comparisons are outside these measured intervals.

| Seed method | Seed size | Cases | Seed transfer, ns | Later target write, ns |
|---|---|---:|---:|---:|
| copy/write | 1 byte | 16 | 990–2660 | 480–670 |
| copy/write | 7 bytes | 16 | 980–2250 | 480–540 |
| copy/write | 4096 bytes | 16 | 1040–2260 | 600–660 |
| file splice | 1 byte | 16 | 1570–3510 | 860–1070 |
| file splice | 7 bytes | 16 | 1540–4510 | 860–1280 |
| file splice | 4096 bytes | 16 | 1530–6610 | 870–1940 |

Closing the source before reading takes **4450–34530 ns** in 24 copy cases
and **4170–14550 ns** in 24 splice cases. The largest samples remain in the
CSV. These elapsed times include native syscall work and guest scheduling.
Copy timing omits the preceding source read, so this is not a fair complete
copy-versus-splice throughput comparison. It answers a bounded ownership
question; no code-quality, ordinary-call overhead or replacement-latency
claim follows from it.

## What it teaches and limits

[Shmem splice source](../../../../../kernel/mm/shmem.c) obtains a source folio and
passes it to [splice_folio_into_pipe](../../../../../kernel/mm/filemap.c). That
function inserts the source page, offset and length, stores
`page_cache_pipe_buf_ops`, leaves flags zero and takes a folio reference.
[Pipe write source](../../../../../kernel/fs/pipe.c) merges only into buffers with
`PIPE_BUF_FLAG_CAN_MERGE`. [Page-cache pipe operations](../../../../../kernel/fs/splice.c)
provide confirmation and release of the held page. The native measurements
match these different storage and method lifetimes.

A pipe buffer's abstract state includes shared page storage and stored
operations, alongside bytes and current file flags. Replacing that page with
an independent byte copy could suppress a later source mutation. Treating
all ordinary buffers as mergeable could write into shared file storage.
Treating source-file close as the end of every related buffer's lifetime
would miss a queued reference and its methods. Runtime migration and code
retirement must therefore follow those references and preserve their native
semantics. These are implications of the observed states, not executed
migration or retirement protocols.

This experiment uses one controlled source, one pipe and sequential native
operations. All code stays resident. It measures page equality, buffer
metadata and read outcomes, not general reference-count balance, eventual
page reclamation, old-code unloading, BTF migration, per-process views,
compiled eBPF execution or stock admission.

## Raw output and extraction

Five compressed files are retained under the cited run: `build.log.gz`,
`console.log.gz`, `commands.json.gz`, `summary.txt.gz`, and
`compiler-qemu.txt.gz`, totaling **26,856 bytes**. The command and summary
originals were compressed losslessly and retained until publication; only
those uncompressed duplicates are removed after this analysis and CSV are
pushed. The console is unchanged.

Two kernel messages split intact field names in row 3. The mouse message at
1.423887 s appears between `b` and `efore_len1=0`; the CPU 1 watchdog message
at 1.425753 s appears between `bef` and `ore_flags1=0`.
[extract.py](extract.py) removes only those exact insertions from its parsing
view and preserves both fragments and the row index as CSV records. It
invents no field or number. The resulting 96 case records have all 103 raw
fields, plus derived merge, sharing, close and byte-accounting fields.
Re-extraction matched the published CSV byte for byte. No guest rerun or
whole-image batch was needed.
