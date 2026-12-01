# A third sleeping fault in a repeated retry context

The one real KVM run
[`results/px1-mapping-copy-third-fault-20261010a/`](../../../../../results/px1-mapping-copy-third-fault-20261010a)
executed the native module and C++ client in this directory. The
[adjacent key CSV](measurements.csv) contains 56 rows, 529 columns and
156,885 bytes. The guest reports `PX1_CLIENT cases=56 status=pass`,
`PX1_EXIT=0` and balanced module totals. No BPF program was loaded, no
component was switched or retired, and no whole-image batch ran.

This follows [second rebinding](../mapping-copy-second-rebind/README.md),
which observed a new-layout fault entered with TRIED already set after two
original sleeping callbacks. The question here is whether that replacement
can also unlock and sleep, then return RETRY after its mapping disappears.
The matrix compares leaving a final hole with binding a third owner,
destination offsets 1–7 modulo eight, prefixes 8/32 bytes and ordinary/
underscored copy APIs. These are 56 bounded cases on the measured x86 copy
path. Offset zero, signals and other CPU copy paths remain untested.

Call the original owner A, the middle replacement B and the final replacement
C. A and C use the same first layout, but different allocations, files, object
IDs, magic and fill bytes. B uses a second layout with both its containing
magic and page-header fields in different positions. Thus returning to the
first layout at the same address does not return to A's identity. The task
name selects allocations only in this native fixture; callbacks remain bound
to their actual files. This does not implement a per-process kernel or migrate
any struct. Each object independently holds three physical pages.

A has a three-page read-only shared mapping. Its reader descriptor is closed
and verified EBADF. Main prefaults page zero, arms A's two sleeping faults,
and starts a separate bulk-copy thread. The source begins `p=8/32` bytes
before page one's boundary and extends 64 bytes into that page. A's kernel
destination starts with 0xEE sentinels and is displaced by `d=1..7` bytes from
an eight-byte-aligned allocation. Its ordinary or underscored native copy is
made once; INFO reports the actual returned uncopied count afterward.

A's page-one fault captures file/owner/mm, pins its file, drops mmap's read
lock and waits. Main's first UNMAP waits for entry, removes that page, then
discards page zero's translation with MADV_DONTNEED. A 10-ms timer releases
the callback, which validates A, puts its pin and returns VM_FAULT_RETRY
without touching its old VMA. Native word-copy exception recovery then
accesses page zero. A's later callback takes a separate pin, unlocks and
sleeps. Main's second UNMAP waits for that entry and removes both old edges.

During this second sleep main creates B, maps only its nonresident page zero
at A's old address and closes/verifies EBADF for B's reader descriptor.
Page one and two remain holes. B is armed to sleep on its page-zero fault;
no user read prefaults it. A second 10-ms timer releases A's later callback.
Address retry enters B with TRIED already set. B takes its own file pin,
unlocks mmap and waits using its own completion/timer storage.

Main's third UNMAP waits for B's entry and removes its only mapping. It
records B's pin, A's state and the blocked destination. In half the cases
it then maps nonresident C at the same page-zero address and closes/verifies
EBADF for C's reader descriptor; the other half leaves that address a hole.
A third 10-ms timer releases B. B validates its own original second-layout
file and page magic, puts the pin and returns VM_FAULT_RETRY. The client joins
the bulk-copy thread and records owners, faults, residency and bytes before
any verification read. With C mapped, verification checks its layout and
every source-prefix byte, adding no fault. Final unmap/endpoint cleanup runs
in both groups. Timers are canceled before an allocation is freed.

Only this prototype's ARM/fault behavior changes from the prior fixture.
ARM mode one selects A's original two fault gates; mode two selects B's
page-zero gate. The sleeping-path guard still requires ALLOW_RETRY and
rejects RETRY_NOWAIT/VMA_LOCK, so its mmap read-lock contract holds. It no
longer rejects TRIED. The
[Linux flag contract](../../../../../kernel/include/linux/mm_types.h) explicitly
permits ALLOW_RETRY plus TRIED for repeated retries; the
[fault handler](../../../../../kernel/arch/x86/mm/fault.c) repeats address lookup
after RETRY. This is a native module experiment, not a kernel/verifier change.
The completion waits deliberately model finite sleeps, not signal handling.

| Observation | Final hole | Final C mapping |
|---|---:|---:|
| Cases | 28 | 28 |
| A first fault: flags / result | 2580 / 1024 | 2580 / 1024 |
| A second fault: flags / result | 2580 / 1024 | 2580 / 1024 |
| B third fault: flags / result | 2612 / 1024 | 2612 / 1024 |
| B third wake: reader / VMAs / file references | 1 / 0 / 1 | 1 / 0 / 1 |
| B resumed valid second-layout owner and magic | 28 | 28 |
| C native fault entries | 0 | 28 |
| C native fault flags | — | 2612 |
| Extra verification faults | 0 | 0 |

A's initial user prefault had flags 2644, adding USER to 2580. B's 2612 adds
TRIED instead and retains ALLOW_RETRY. It is the third entered sleeping
callback within one copy, but remains in the second native fault's repeated
retry context. C also enters with 2612 when present. Its normal unarmed
method returns its page; it does not sleep. B's pin is its file's sole
reference after unmap, yet its entered owner remains valid. A/C sharing a
layout does not change these distinct callback/file identities.

A separate observation concerns final file release. While B slept, every A
snapshot had zero VMAs, zero explicit pins, three completed fault callbacks,
`copy_done=0`, one unreleased reader endpoint and a zero reader-release
timestamp. A's second callback had already put its final pin and returned;
its release method had not yet run. The
[local fput implementation](../../../../../kernel/fs/file_table.c) drops the file
reference and normally queues final release as task work for a user task.
That explains why the same bulk-copy thread could sleep in B before the
queued A release ran. This source explanation is not a task-work trace or a
license to use a file after putting its last reference.

Both A and B releases ran after B's third callback end marker and before the
bulk-copy ioctl returned. B's recorded release preceded A's in all 56 cases.
A's release was 10.120530–10.252430 ms after its second callback's marker in
hole cases and 10.149680–11.936080 ms in rebound cases. These intervals include
the entire subsequent intentional wait. A released 7.26–49.03 µs after the
third callback's marker; B released 2.97–44.46 µs after it. Reader snapshots
measure release completion, not a usable reference count after fput. The
writers independently retained each allocation for inspection throughout.

For component effects, putting the final explicit pin and draining an entered
callback are distinct from executing a pending release method. An effect
ledger must account for those deferred methods and whatever effects they
produce. Native file/module owners retain code here, so no old code was freed
or switched. Callback completion counters and end timestamps precede
validation/fput/return and do not prove machine-code quiescence.

Let `p` be the prefix and `d` its destination offset. All four blocked
snapshots—first sleep, second sleep, third sleep and after final rebinding—
were identical. They stored eight A bytes for `p=8`, or `32-d` A bytes for
`p=32`, then sentinels. B never supplied a source byte: its first page-zero
read had not completed before B returned RETRY.

| Final native copy | Final hole | Final C mapping |
|---|---|---|
| Uncopied count | `64+d` | 64 |
| Reported copied count | `p-d` | `p` |
| Ordinary bytes | `p-d` A bytes, `64+d` zeroes | `p-d` A bytes, `d` C bytes, 64 zeroes |
| Underscored bytes, p=8 | Eight A bytes, then sentinels | `8-d` A bytes, `d` C bytes, then sentinels |
| Underscored bytes, p=32 | `32-d` A bytes, then sentinels | `32-d` A bytes, `d` C bytes, then sentinels |

Outside-range guards remained intact. The seven ordinary eight-byte-prefix
hole cases erased 28 A bytes already stored before the sleeps. Their seven
underscored counterparts retained 28 A bytes beyond reported progress.
Rebinding cases read 112 C prefix bytes: 56 overwrote already stored A bytes
and 56 filled previously untouched sentinels. They preserved no original
bytes beyond progress and erased none by zero padding. All 96-byte buffers
were extracted and checked, rather than relying only on byte-count summaries.

These bytes follow the
[x86 copy source](../../../../../kernel/arch/x86/lib/copy_user_64.S): its initial
word store and destination alignment can leave word-copy exception recovery
starting `d` bytes before the page boundary. That byte read first entered
A's later fault, then B, then C or the final hole. The
[ordinary copy wrapper](../../../../../kernel/include/linux/uaccess.h) pads from
reported progress. The measured flags, owners and complete buffers support
this explanation; no guest instruction/register trace was taken. Keeping an
entered file valid does not freeze the user buffer or its current mapping.

| Timing in one guest | Final hole | Final C mapping |
|---|---:|---:|
| MADV_DONTNEED syscall, µs | 4.79–51.42 | 6.69–11.72 |
| B mmap syscall, µs | 2.93–65.86 | 2.84–129.12 |
| C mmap syscall, µs | — | 2.77–41.40 |
| Third unmap body, µs | 4.64–24.69 | 4.55–26.44 |
| First callback wait, ms | 10.120350–10.325290 | 10.132270–10.410700 |
| Second callback wait, ms | 10.105970–10.333020 | 10.130040–10.348300 |
| Third callback wait, ms | 10.104420–10.243320 | 10.131840–11.919360 |
| Full bulk-copy ioctl, ms | 30.443760–30.920590 | 30.555480–32.302810 |

Each timer requested 10 ms. Third wake delays were 10.025050–10.140810 ms
with a hole and 10.023820–11.664780 ms with C. Waits include main-thread work
and wake scheduling. UNMAP body measurements exclude waiting for entry;
the second and third ioctls include the prior deliberate sleeps. B entry
was 1.85–12.33 µs after A's second callback marker; C entry was 1.42–37.98 µs
after B's third marker. These include return/lookup dispatch, not just fault
bodies. Scheduling outliers are retained; these are observations rather than
latency guarantees.

Module totals were 140 allocations/frees and clean reader releases,
420 allocated/freed pages, 252 VMA opens/closes, 252 mapping faults,
168 sleeping callbacks/wakes/retry returns/unmap calls, 168 pin gets/puts
and 56 short copies. The 252 faults comprise 56 initial A prefaults,
112 later A callbacks, 56 sleeping B callbacks and 28 ordinary C callbacks.
The 224 VMA closes during incomplete faults comprise A's three pages and B's
one page in every case. Live objects, wrong layouts, dirty releases and
mapping stores were zero. C verification added no fault.

The guest identifies Linux `7.1.8-00269-gb809cfaaf37b-dirty #63 SMP
PREEMPT_DYNAMIC`, built October 3 with GCC `13.3.0` (Ubuntu
`13.3.0-6ubuntu2~24.04.1`) and GNU ld `2.42`. Host GCC/G++ are that version;
QEMU is `8.2.2` (Debian `1:8.2.2+ds-0ubuntu1.18`). The unchanged
[small runner](../../runtime/rcu-function-switch/run.py) uses KVM, host CPU, four CPUs
and 512 MiB; the static C++17 client uses O2, pthread and Wall/Wextra/Werror.
Every measured row reports ERMS/FSRM absent. Existing image/object files were
read in place; no canonical IR, BTF or image was copied. This workstream changed no
kernel or product file.

The console switched to kvm-clock at 0.634547 s and reported a watchdog read
timeout at 2.437419 s and TSC instability/inter-CPU skew at
9.437366–9.438291 s. No later clocksource switch was reported. Eight kernel
serial insertions split rows 0, 4, 27, 28 and 55: mouse enumeration, a watchdog
timeout, two task-stack-depth notices, three TSC notices and the module's
own result line. The latter interrupted row 55's sentinel value. Totals are
extracted from the original line before joining that exact split. Console
streams can interleave while previously written client text is transmitted;
the module summary is not evidence it unloaded during a live copy.

Extraction also caught a client reporting-name collision. The raw name
`a_third_faults` occurs twice per row: the earlier scalar is A's page-two count
(zero), and the later third-sleep snapshot is its total fault count (three).
The extractor preserves both by their explicit schema positions, naming the
first `a_page_two_faults`, before constructing a dictionary. It checks unique
CSV names. The committed client fixes that first output label; this is the
only post-run client change and does not change execution or any measured
value. An ordinary dictionary would have silently lost the first value.
The initial extractor failed before writing the CSV, rather than accepting
the collision. No KVM rerun or plausible replacement value was used.

Raw contains `console.log.gz`, `summary.txt.gz`, `build.log.gz`,
`commands.json.gz`, `compiler-qemu.txt.gz`, `derived-ranges.json.gz` and
`copy-assembly.txt.gz`, totaling 79,366 bytes. The last is host disassembly
of the existing copy object, a diagnostic rather than guest tracing.
Derived ranges come from the committed CSV. Temporary module/client/initramfs
builds were removed by the runner; gzip replaced text representations
losslessly. All compressed raw remains untracked and retained. This analysis
and CSV cover the only results directory created for the prototype.

[extract.py](extract.py) verifies the complete matrix, all five byte snapshots,
three sleeping owners and pins, final C/hole behavior, deferred-release times,
flags, residency, object counts and totals. Re-extraction reproduced identical
CSV bytes; raw gzip integrity, local links and scoped whitespace checks
passed. The [lesson](../../../../../archive/lessons/faulting-mapping-copies.md#px1-mapping-copy-third-fault)
records legal repeated retry, deferred release and the observed output-name
trap. LS maintains the lesson index.
