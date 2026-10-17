# A rejected occupied-ring shrink preserves the old pipe state

The next question from [the empty-ring resize prototype](../pipe-ring-resize-cache/README.md)
is answered by two native KVM runs. Rejected shrink preserved all observed
old queue, cache and accounting fields. Successful shrink replaced the array
without replacing its queued pages or stored methods. A one-slot ring cannot
hold two buffers even when their combined length is only two bytes.

## Execution and reporting evidence

This analysis and adjacent [measurements.csv](measurements.csv) cover both
raw directories created:

- `results/px1-pipe-ring-shrink-rejection-20261010a/`: first 48-case KVM run,
  followed by a failed duplicate-field diagnostic and recovery of its records.
- `results/px1-pipe-ring-shrink-rejection-20261010b/`: corrected client,
  another 48-case KVM run, with no duplicate field names.

Both native module/client builds and both guest executions passed on their
first attempt. There are no failed guest or build runs. The CSV has 96 case
records, two client results, two module results, two derived totals, one
console-reassembly record and one host-extraction failure: 104 records,
78,437 bytes, below 1 MB. Each case preserves all 248 emitted integer values,
with one label-repair indicator and three derived fields. The full field
union, including evidence records, has 274 columns.

| Retained gzip file | First run bytes | Corrected run bytes |
| --- | ---: | ---: |
| `build.log.gz` | 60 | 60 |
| `commands.json.gz` | 415 | 414 |
| `compiler-qemu.txt.gz` | 428 | 428 |
| `console.log.gz` | 18,193 | 18,211 |
| `summary.txt.gz` | 8,581 | 8,687 |
| `first-duplicate-client.cpp.gz` | 2,947 | — |
| `first-duplicate-check.py.gz` | 389 | — |
| `first-duplicate-check.log.gz` | 178 | — |
| Total | 31,191 | 27,800 |

All thirteen compressed raw files are retained, totaling 58,991 bytes.
Uncompressed command/summary duplicates are removed only after this analysis
and CSV are pushed and equality with their gzip versions is checked.

The unchanged [small KVM runner](../../runtime/rcu-function-switch/run.py) builds the
small native observer with configured Kbuild and a static C++17 client, then
boots the existing `.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`
directly with `-enable-kvm -cpu host -smp 4 -m 512`. BusyBox, module and client
form a small temporary initramfs. Canonical IR, BTF and images are not copied.
No whole-image batch or eBPF admission runs.

Both consoles identify `Linux 7.1.8-00269-gb809cfaaf37b-dirty`, build #63,
SMP PREEMPT_DYNAMIC, Sat Oct 3 23:25:12 UTC 2026. The dirty suffix is retained.
Host identities are GCC/G++ 13.3.0 (Ubuntu 13.3.0-6ubuntu2~24.04.1), GNU ld
2.42 and QEMU 8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.18). Out-of-tree module taint
appears at guest times 1.355017 and 2.400292 respectively.

The first console switches to kvm-clock at 0.788107 and reports a CPU 1
clocksource-watchdog read timeout at 1.441640, inside row 0. The second
switches to kvm-clock at 0.661095 and reports a CPU 1 watchdog timeout at
1.440209, before the module loads. Neither console reports a later clock
source change or TSC instability. These notices remain in raw. There is no
WARNING, Oops or kernel BUG. User timestamps use `CLOCK_MONOTONIC`; the real
RCU interval uses `ktime_get_ns`. Exact positive differences and ordered
timestamps do not establish clock accuracy or a latency bound.

## The initial field-name collision

The first client emitted input `seed_bytes=1`, `7` or `4096` and later emitted
`seed_bytes=4096` or `8192` for the warm seed snapshot. All 48 rows therefore
have two different values under the same name. A strict field diagnostic
returned 1 on row 0 with `ValueError: ambiguous CSV keys`; its exact source,
output and original client are compressed in the first directory.

The client repair changes only the input output label to
`queued_chunk_bytes`. The second KVM run executes that repaired client.
The extractor also recovers every first-run case by renaming only the first
literal `seed_bytes` label between `wrapped` and `path`. It retains both
original integer values and records `input_name_repaired=1` on those 48
cases. No numerical value is inferred, overwritten or copied from the
second run. A duplicate-key rejection protects the observed data-loss bug.

The first run also contains one intact notice inserted between `grace_ta`
and `il=4 grace_slots=2`. The extractor removes only the exact observed
1.441640 watchdog fragment from its parsing view. The CSV stores that full
fragment, including CRLF, as a reversible JSON string. The compressed console
is unchanged. Unknown insertions are not stripped and missing fields are
not invented. The corrected run needs no console reassembly.

## Setup and observed state

Each run covers one/two warm pages × contiguous/wrapped queue ×
1/7/4096 bytes per file buffer × failed/successful shrink × two repetitions:
48 fresh pipes. Each pipe starts with a four-slot, 16,384-byte ordinary ring.
The client writes and consumes full anonymous pages, leaving one or two
`tmp_page` entries, each with reference count one. Extra one-byte write/read
cycles position the empty ring at tail 4 for contiguous slots 0/1 or tail 3
for wrapped slots 3/0. The first cached page is reused by these positioning
cycles without losing the second cache entry.

A two-page memfd contains `#` and `@` histories. Separate real file-to-pipe
`splice` calls queue one buffer from each source page. Closing the source
before the queued snapshot leaves both buffers present, each with observed
reference count one, offset zero, flags zero and its original native file
operations table. The observer saves page and method addresses as integers
and only compares them. It neither edits metadata nor pins pages. Saved
addresses are never dereferenced. Pages remain owned by the queue or cache
through the identity comparisons; no identity is asserted after final close.

The client requests 4,096 bytes for the failure path or 8,192 bytes for the
successful control, then observes the pipe after the call and after actual
`synchronize_rcu`. It reads the complete queued `#` then `@` history, verifies
the anonymous cache still exists, writes seven `N` bytes from the first
cached page, closes the writer, and drains through EOF. Eight snapshots per
case give 384 observations and 48 grace periods per run.

| Observation | First run | Corrected run | Combined |
| --- | ---: | ---: | ---: |
| Rejected shrink, `EBUSY` | 24 | 24 | 48 |
| Wrapped rejected shrink | 12 | 12 | 24 |
| Rejected with only two queued bytes | 8 | 8 | 16 |
| Rejected with byte count ≤ 4,096 | 16 | 16 | 32 |
| Successful two-slot shrink / array replacement | 24 | 24 | 48 |
| Cached-page sets retained through grace | 48 | 48 | 96 |
| First cached page reused after draining file buffers | 48 | 48 | 96 |
| Exact returned bytes | 426,672 | 426,672 | 853,344 |
| EOFs / history errors | 48 / 0 | 48 / 0 | 96 / 0 |

For every rejection, the observed ring pointer and head/tail stay unchanged,
capacity, maximum usage and `nr_accounted` remain four, and the observed
per-user `pipe_bufs` stays four. Both queued page identities, offsets,
lengths, flags, reference counts and stored method pointers remain unchanged;
so do both cache slots. The same state remains after grace.

For every successful control, the array pointer changes, head/tail become
2/0, and capacity, maximum usage, `nr_accounted` and observed per-user
accounting become two. The wrapped or contiguous queued buffer order,
pages and methods survive the copy; separate caches still own one or two
anonymous pages. Draining file buffers does not populate or consume the
anonymous cache. Every subsequent write uses cached page ID 1 with native
anonymous flags 16 and reference count one. Its final read restores that
cache entry. When present, page ID 2 remains cached throughout.

## Timings

Each entry is observed minimum / median / maximum ns across 24 cases.
Initial capacity setup is excluded; failed and successful requested shrinks
are measured as user syscall intervals. Snapshot/control overhead is not
part of the measured resize interval.

| Interval | First rejected | First successful | Corrected rejected | Corrected successful |
| --- | ---: | ---: | ---: | ---: |
| Resize | 750 / 1,980 / 2,830 | 1,060 / 1,490 / 2,130 | 970 / 1,815 / 2,540 | 1,640 / 2,070 / 2,770 |
| Native RCU grace | 11,854,580 / 17,348,330 / 23,114,620 | 7,982,180 / 18,475,760 / 25,730,360 | 6,352,880 / 13,606,875 / 120,129,900 | 9,718,300 / 14,837,550 / 134,360,330 |
| Queued history read | 4,120 / 10,470 / 26,420 | 4,540 / 12,245 / 21,810 | 3,740 / 13,295 / 41,420 | 5,120 / 13,315 / 84,780 |
| Cached-page rewrite | 930 / 1,645 / 3,020 | 970 / 1,750 / 2,250 | 910 / 1,950 / 3,290 | 890 / 1,965 / 2,770 |
| Final drain to EOF | 780 / 965 / 1,400 | 800 / 980 / 1,240 | 750 / 1,035 / 2,150 | 830 / 1,080 / 2,520 |

The two native runs do not isolate a causal difference in failure/control
cost. Host scheduling and the clock watchdog notices remain limitations.
No ordinary compiled-call or eBPF replacement overhead is measured.

## What it teaches and what remains open

Source inspection explains the observations: [`pipe_resize_ring`](../../../../../kernel/fs/pipe.c)
allocates a provisional array, then rejects `nr_slots < occupancy` before
copying or changing the old ring. `pipe_set_size` adjusts per-user accounting
before that call and reverses it on failure. This internal preparation order
is source-derived; the observer measures only before/after state, not the
transient allocation or accounting change.

Inference for migration: preserving old state on failure includes accounting
outside the replaced object and separately owned cached storage, as well as
queued bytes and future method targets. Byte count alone cannot reconstruct
buffer occupancy or determine whether a ring shrink is legal. These are
requirements for the eventual compiled transition under
[design switching and rollback](../../../../../docs/design.md#safety), not an
implemented runtime protocol.

This sequential native control exercises an actual early failure before
old-state publication. It does not test failure after partial copying,
allocation failure, concurrent readers/writers, sleeping-writer wakeup,
BTF-generated migration, eBPF verification, code unloading or removal of
future callback targets. Native operations code remains resident throughout.
Successful reads demonstrate usable retained methods and data, not safe
retirement of an old component. The next question is growth/rejection while
a native writer is already sleeping on a full ring.
