# A moved anonymous pipe buffer can append while its page is shared

The 48-case native KVM run answers the next question from
[the whole-buffer move prototype](../splice-operations-transfer/README.md).
Every small whole-buffer move retains the original page and merges the later
append, including all eight cases with a live `tee` alias and two page
references. The alias retains its original byte range and returns none of
the appended tail. The 24 `tee` destinations and eight full-page moves put
the tail in a different page. Every actual read history matches.

## Evidence and execution

This analysis and the adjacent [measurements.csv](measurements.csv) cover
both directories created for this prototype:

| Raw directory | What ran | Retained compressed files | Bytes |
| --- | --- | ---: | ---: |
| `results/px1-splice-moved-page-append-20261010a/` | Native module build failed; no client build or KVM | 3 | 2,115 |
| `results/px1-splice-moved-page-append-20261010b/` | Corrected module and client build, then actual KVM | 5 | 22,901 |

The first directory contains `build.log.gz`, `probe-first-failure.c.gz` and
`compiler-qemu.txt.gz`. The second contains `build.log.gz`, `commands.json.gz`,
`compiler-qemu.txt.gz`, `console.log.gz` and `summary.txt.gz`. All compressed
raw is retained. Uncompressed command/summary duplicates are removed only
after this analysis and CSV are pushed and equality with their gzip versions
is checked.

The initial module compile failed at `probe.c:54:13` with implicit declaration
of `page_ref_count`, under `-Werror=implicit-function-declaration`. Kbuild
returned 2. The observer had included `pipe_fs_i.h` but not the declaring
`linux/page_ref.h`. The failed source was archived before adding that single
include; warnings were kept enabled. The corrected build, first guest run
and first extraction passed. This extends the
[existing declaration/header lesson](../../../../../archive/lessons/freestanding-link-dependencies.md).

The unchanged [small runner](../../runtime/rcu-function-switch/run.py) uses
`qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 512`, the existing
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`, and a temporary small
initramfs containing BusyBox, the observer module and static C++ client.
No canonical IR, BTF or kernel image is copied; no whole-image batch runs.
The build uses GCC/G++ 13.3.0 (Ubuntu 13.3.0-6ubuntu2~24.04.1), GNU ld 2.42,
and QEMU 8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.18).

The actual guest banner is `Linux 7.1.8-00269-gb809cfaaf37b-dirty`, build #63,
SMP PREEMPT_DYNAMIC, Sat Oct 3 23:25:12 UTC 2026. This identifies the native
test kernel as executed, including its dirty suffix. It is no claim of stock
BPF admission. Out-of-tree module taint is reported at guest time 1.107043.
The clock source switches to kvm-clock at 0.609451; the CPU 3 watchdog read
at 2.422838 times out. No WARNING, Oops, kernel BUG, TSC-unstable notice or
later clock-source change is present. Every measured interval is positive,
and each case's recorded timestamps remain ordered. These observations
establish no timing bound.

Two kernel notices interrupt client rows mid-field:

| Case | Original field fragments | Exact inserted notice |
| ---: | --- | --- |
| 1 | `seed_q2_fla` + `gs0=0` | At 1.274652, ImExPS/2 mouse registration at `/devices/platform/i8042/serio1/input/input3` |
| 9 | `transferr` + `ed_q1_match0=1` | At 2.422838, clocksource watchdog remote CPU 3 read timed out |

The extractor rejoins only these exact observed fragments with their intact
notices. The original gzip console is unchanged; both inserted notices have
separate CSV records. It does not synthesize missing values or suppress
unrecognized output.

## Setup and observations

The client creates three ordinary, non-packet pipes, each with 8192-byte
capacity and a 4096-byte guest page size. It writes `#` repeated 1, 7 or
4096 times to the original pipe. If selected, real `tee` creates the alias
before transfer. The destination receives the entire buffer through either
real pipe-to-pipe `splice` (method 0) or real `tee` (method 1). Both original
pipe descriptors then close. A real ordinary destination `write` appends
`A` or `ABCDEFG`. Both survivor writers close, and the readers drain to EOF.

The client compares every returned byte with `seed + tail` at the destination
and exactly `seed` at the alias (or empty history when no alias was created).
The native module observes the actual queue under its pipe mutex. It obtains
a temporary reader-file reference, saves the original page address only as
an integer for equality checks, never dereferences that saved address, and
takes no additional page reference. It does not edit operations, flags,
lengths or pages. There are no concurrent pipe users during a snapshot.

Each case records all three queues at six stages: initial seed, after the
optional alias, after transfer, after original close, after append and after
drain. The resulting 864 ioctls expose each queue's presence, slot count,
byte count, first two buffer offsets/lengths/flags/page reference counts,
equality to the original page and equality of its first two pages. Closed
original descriptors are explicitly represented as absent, rather than
reused for an observation. Final destination observations mark 48 completed
cases; both survivor queues are empty in every case.

The CSV has 48 case rows with all 272 raw integer fields and three derived
fields, plus client result, module result, derived totals, the build failure
and two console reassemblies: 54 records and 41,074 bytes, below 1 MB. The
extractor checks the complete Cartesian set of two methods, three seed
lengths, two tails, two alias choices and two repetitions. It verifies all
six sets of queue fields, timing arithmetic and byte counts against the
actual emitted result lines.

## Results

| Destination transfer | Seed length | Cases | Merge into original page | Separate tail page | Merge with live alias |
| --- | --- | ---: | ---: | ---: | ---: |
| Whole-buffer splice | 1 or 7 | 16 | 16 | 0 | 8 |
| Whole-buffer splice | 4096 | 8 | 0 | 8 | 0 |
| Tee copy | 1 or 7 | 16 | 0 | 16 | 0 |
| Tee copy | 4096 | 8 | 0 | 8 | 0 |

The original seed has one reference and `CAN_MERGE` (flag value 16). Creating
an alias adds one reference, copies its page pointer and clears the alias's
merge flag. A whole-buffer splice moves the seed without an additional
reference and retains destination flag 16. A destination tee instead adds
one reference and has flag 0. Closing the original returns both transfer
methods to one reference without an alias, or two with an alias. Thus the
append controls compare the same original-page reference count and page
identity, while differing in destination flags.

For small seeds, all whole-buffer destinations grow their first buffer to
`seed_bytes + tail_bytes`, retaining the same original page, flag 16 and
reference count. All tee destinations keep the first buffer length and flag
0 and add a second anonymous page with flag 16 and one reference. Full-page
seeds force the same separate tail in both methods. No separate tail page
matches the original or the destination's first page.

All 24 live aliases retain length `seed_bytes`, flag 0 and the original page
with two references at the post-append observation. This includes the eight
shared merges: the destination grows its range while the alias range stays
fixed. Example case 2 moves a one-byte seed with an alias, then appends one
byte. The destination has one two-byte buffer on the original page with two
references; the alias has one one-byte buffer on that same page. Reads return
`#A` and `#`. In control case 26, the destination tee has flag 0, so the same
append creates another page and returns the same strings. Case 16's full-page
move also creates a separate tail despite flag 16.

Destinations return 65,856 bytes, aliases 32,832 bytes, totaling 98,688, with
96 EOF observations and zero history errors. There are 16 merges, eight
shared merges and 32 separate tails. An inactive alias pipe is still closed
and read to EOF, producing an empty checked history. Original contents left
by destination tee are discarded by closing that original pipe; they are
not counted as returned bytes. Page comparisons apply while the buffers are
queued; empty final queues do not establish physical page freeing.

## Measured costs

These are native guest syscall intervals from `CLOCK_MONOTONIC`, in
nanoseconds. They include syscall and scheduling costs and are not compiled
component call costs. Small combines seed lengths 1 and 7, both tail lengths
and two repetitions; full means seed length 4096.

| Transfer | Alias | Seed | Cases | Transfer min / median / max ns | Append min / median / max ns |
| --- | --- | --- | ---: | --- | --- |
| Whole splice | No | Small | 8 | 2320 / 2650 / 3120 | 600 / 805 / 1580 |
| Whole splice | Yes | Small | 8 | 1350 / 2035 / 2840 | 560 / 575 / 850 |
| Whole splice | No | Full | 4 | 2270 / 2310 / 2360 | 660 / 860 / 1360 |
| Whole splice | Yes | Full | 4 | 1230 / 2190 / 2450 | 680 / 725 / 770 |
| Tee | No | Small | 8 | 940 / 2000 / 2980 | 610 / 695 / 1350 |
| Tee | Yes | Small | 8 | 610 / 795 / 870 | 610 / 725 / 1320 |
| Tee | No | Full | 4 | 1790 / 2130 / 2880 | 670 / 780 / 880 |
| Tee | Yes | Full | 4 | 740 / 825 / 900 | 680 / 765 / 1200 |

Draining both survivor pipes takes 2530–58150 ns. The 58150 ns case 47 and
26680 ns case 41 are retained, without filtering. Cases run in loop order,
with two repetitions rather than randomized trials. The table describes
this run's costs, not a causal performance advantage or latency guarantee.

## What it teaches

The [native pipe writer](../../../../../kernel/fs/pipe.c) checks the stored merge
flag and available space before extending the last buffer; it does not
require a unique page reference at that point. The
[whole-buffer splice and tee paths](../../../../../kernel/fs/splice.c) preserve or
clear that flag as observed here. Page identity, page lifetime, buffer
permission and queued byte range are separate state.

For component migration, inference from these observations is that a page
reference count cannot stand in for a buffer's write permission or range.
Treating every shared page as immutable would change these ordinary Linux
append decisions. Treating shared page pointers as shared mutable buffer
lengths would wrongly expose the new tail through the alias. Preserving the
observed behavior requires shared backing plus each buffer's independent
range and merge flag. This is the
[new runtime lesson](../../../../../archive/lessons/px1-moved-pipe-page-append.md).

The existing design owns runtime migration and source semantics. No buffer
migration, code switch, RCU retirement, eBPF compilation or verifier admission
is executed here. This small sequential native experiment answers one page
ownership question; it does not establish concurrent safety or equivalence
for all pipe operations.

Next question: does consuming a shared anonymous buffer cache its page for a
later write in that pipe, or does the remaining alias prevent reuse?
