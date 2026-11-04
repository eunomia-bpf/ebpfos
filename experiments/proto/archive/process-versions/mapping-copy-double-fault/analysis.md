# Two sleeping native fault callbacks in one copy

The real KVM run
[`results/px1-mapping-copy-double-fault-20261010a/`](../../../../../results/px1-mapping-copy-double-fault-20261010a)
executed this directory's native kernel module and C++ client. Its
[adjacent key data](measurements.csv) contains 56 rows, 298 columns and
90,300 bytes. The single guest reports `PX1_CLIENT cases=56 status=pass`,
`PX1_EXIT=0` and the balanced module totals below. No BPF program was loaded
and no verifier admission, component switch or whole-image run is claimed.

This follows the [earlier refault experiment](../mapping-copy-prefix-refault/README.md),
which observed 28 native page-zero recovery faults after discarding its
translation while page one slept. Here that second callback also sleeps
and loses its own mapping. The experiment distinguishes its entered file
reference from the remaining mapping owners and from native copy progress.

The matrix uses two second-unmap choices, offsets 1–7 modulo eight,
8/32-byte source prefixes and ordinary/underscored copy APIs. Offset zero
is omitted because the previous run found no native page-zero recovery
entry there. These 56 bounded cases test the stated second-callback question;
they do not establish behavior on other CPU copy paths or under signals.

The fixture creates a three-page read-only shared mapping from a reader
file. The client closes that file descriptor and verifies EBADF, prefaults
page zero, then arms the module. The source range starts 8 or 32 bytes before
page one's boundary and extends 64 bytes into page one. The 103-byte aligned
kernel destination is filled with 0xEE and displaced by the chosen offset.
The writer endpoint retains the shared allocation for inspection throughout.
The main task uses the fixture's other layout selector, but both fault
methods remain those of the original view-one reader. This selector is a
native fixture choice, not an implementation of per-process kernels.

A second thread starts one bulk `copy_from_user` or `__copy_from_user` call.
The page-one callback captures the file, owner and mm, takes a file reference,
drops mmap's read lock, signals entry and waits. Main's first UNMAP ioctl
waits for that entry, removes only page one with `vm_munmap`, then records
owners and the blocked destination. It discards page zero's translation with
MADV_DONTNEED and confirms its residency becomes zero while page two remains
mapped and nonresident. INFO uses a separate stack destination and does not
read the source mapping.

A 10-ms timer wakes the first callback, which validates its original reader
and page magic, puts its pin and returns VM_FAULT_RETRY without touching the
old VMA. The native copy's exception recovery then accesses page zero again.
Its callback has an independent completion, timer, file pointer and measured
state. It takes a second file pin, drops mmap's read lock and waits. Main's
second UNMAP ioctl waits for this new entry before removing page zero alone
or the whole original three-page range, which also removes page two. Another
10-ms timer wakes the second callback. It validates the original reader and
page magic, puts the second pin and returns VM_FAULT_RETRY. The client joins
the copy thread and records its result before final unmap/endpoint cleanup.

The timers have separate storage and are canceled before the allocation is
freed. RELEASE encodes its stage in bits above the low byte and its delay in
that low byte. UNMAP carries its stage in the request; body timestamps exclude
its wait for callback entry. The completion choreography creates the two
races deliberately and is confined to this prototype.

| Observation | Page zero removed; page two retained | Both remaining mappings removed |
|---|---:|---:|
| Cases | 28 | 28 |
| First wake: reader / VMAs / file references | 1 / 2 / 3 | 1 / 2 / 3 |
| Second wake: reader / VMAs / file references | 1 / 1 / 2 | 1 / 0 / 1 |
| Second wake: completed faults / active explicit pins | 2 / 1 | 2 / 1 |
| Second resumed callback: valid original reader and magic | 28 | 28 |
| Reader / VMAs after the copy ioctl returns | 1 / 1 | 0 / 0 |
| Reader / VMAs after cleanup | 0 / 0 | 0 / 0 |
| Driver faults per object: page zero / one / two | 2 / 1 / 0 | 2 / 1 / 0 |

Initial page-zero prefaults completed before arming. Each object then had
exactly two gated callbacks, both with flags 2580 and result 1024
(VM_FAULT_RETRY). Their flags include ALLOW_RETRY, KILLABLE, INTERRUPTIBLE and
ORIG_PTE_VALID, without USER, TRIED or VMA_LOCK. Prefault flags were 2644,
adding USER. The second callback was a new native fault entry, not a
TRIED re-entry into the first callback. Both recorded callback owners were
view one despite the main task's view-two selector.

During the second sleep, all 56 readers were still alive and had exactly one
explicit active pin. With page two retained its mapping supplied the other
file reference. With both mappings removed, the pin was the reader file's
sole reference. Removing the last VMA therefore did not release that file;
the original endpoint was valid at the wake and at the resumed callback.
Only after the second pin was put did that reader release, recorded
3.28–53.53 µs after the second callback's end timestamp. With page two retained,
reader release waited for final cleanup and occurred 88.94–416.92 µs after
that timestamp. The latter range includes client inspection and final unmap.
These are observed file-release intervals, not code-retirement delays.

Both callbacks' completed counters increment immediately before fput and
return. Their end timestamps are taken before owner validation and fput.
A completed counter/end timestamp alone is not evidence that the callback's
machine-code frame has left. The writer independently retains the common
allocation, and the native file operations and module control retain the
module. No old machine code was freed or replaced in this run.

Let `p` be the requested prefix, `d` the destination offset and `L=p+64` the
copy length. Every native bulk copy returned `64+d`, reporting `p-d` copied.
The full 96-byte destination snapshots establish these formulas:

| Destination observation | 8-byte prefix | 32-byte prefix |
|---|---|---|
| First sleep | 8 original bytes, then sentinels | `32-d` original bytes, then sentinels |
| Second sleep | Identical to first sleep | Identical to first sleep |
| Final ordinary copy | `8-d` original bytes, then `64+d` zeroes | `32-d` original bytes, then `64+d` zeroes |
| Final underscored copy | 8 original bytes, then sentinels | `32-d` original bytes, then sentinels |

Sentinels outside the requested copy range remained intact. In the 14
ordinary 8-byte-prefix cases, padding erased a total of 56 bytes already
stored before the first sleep. In the 14 underscored 8-byte-prefix cases,
56 already stored bytes remained beyond reported progress. Neither API's
32-byte-prefix cases had previously stored bytes beyond reported progress.
No destination byte changed between the two blocked snapshots: the later
page-zero read had not yet completed. Removing that source mapping prevented
native recovery from finishing the last `d` bytes of the prefix, even though
the callback retained its file and physical pages safely.

This explanation is supported by local Linux source and the measured flags,
counts and bytes, rather than a guest instruction/register trace. The
[x86 copy source](../../../../../kernel/arch/x86/lib/copy_user_64.S) copies an initial
word, aligns the destination, performs word copies and handles a word-copy
fault by retrying bytes from the faulting word's source address. That address
can be `d` bytes before the page boundary. Removing page one allows recovery
to try page zero. Discarding its translation creates the later callback;
removing page zero during that callback makes its retry fail too.
The [x86 fault handler](../../../../../kernel/arch/x86/mm/fault.c) retries address
lookup after VM_FAULT_RETRY, adding TRIED within that fault handling.
The [ordinary-copy wrapper](../../../../../kernel/include/linux/uaccess.h) then
zero-pads from the returned progress; the underscored API does not.

| Timing in the same guest | Page zero only | Both remaining mappings |
|---|---:|---:|
| MADV_DONTNEED syscall, µs | 3.08–78.17 | 3.08–80.27 |
| First unmap body, µs | 5.79–13.87 | 5.94–9.24 |
| Second unmap body, µs | 4.65–24.67 | 5.43–27.37 |
| First callback wait, ms | 10.182450–10.360920 | 10.160400–10.380640 |
| Second callback wait, ms | 10.167570–10.748110 | 10.168790–10.352350 |
| First callback end to second entry, µs | 4.62–16.66 | 4.19–30.83 |
| Second UNMAP ioctl, ms | 10.174930–10.844690 | 10.164390–10.302800 |
| Full bulk-copy ioctl, ms | 20.381920–21.126330 | 20.369390–20.887110 |

Each timer was requested for 10 ms: observed wake delays were
10.030900–10.137510 / 10.030390–10.095590 ms with page two retained, and
10.030220–10.058470 / 10.025910–10.049740 ms with both mappings removed.
Callback wait timings include main-thread work and wake scheduling. The
second UNMAP ioctl includes the first deliberate sleep because it waits for
the second callback's entry; its body timing measures removal itself.
The interval between callbacks includes first-callback validation, fput,
return, native retry/fixup and dispatch, rather than just a fault body.
Outliers are retained; these single-guest timings are not a latency guarantee.

The module reports 56 allocations/frees, 168 allocated/freed pages,
168 VMA opens/closes, 56 clean reader releases, 168 fault entries,
112 sleeping faults/timer wakes/retry returns, 112 unmap calls and 112 pin
gets/puts. The 168 entries comprise 56 initial prefaults and 112 sleeping
callbacks. Its 140 closes while a fault was incomplete comprise 56 initial
page-one closes, 56 page-zero closes and 28 additional page-two closes.
All 56 bulk copies were short. Live objects, wrong layouts, dirty releases
and mapping stores were zero. The final client cleanup balances the retained
page-two mappings without reading them, so no verification fault is added.

The guest reports Linux `7.1.8-00269-gb809cfaaf37b-dirty #63 SMP
PREEMPT_DYNAMIC`, built October 3 with GCC `13.3.0` (Ubuntu
`13.3.0-6ubuntu2~24.04.1`) and GNU ld `2.42`. Host GCC/G++ are that same
version; QEMU is `8.2.2` (Debian `1:8.2.2+ds-0ubuntu1.18`). The unchanged
[small prototype runner](../../runtime/rcu-function-switch/run.py) uses `-enable-kvm`,
`-cpu host`, four CPUs and 512 MiB. The static C++17 client uses O2, pthread,
Wall/Wextra/Werror. ERMS and FSRM were absent in all measured rows. The
existing kernel image and copy object were read in place; no canonical IR,
BTF or image was copied. No kernel or product file was modified.

The console switched to kvm-clock at 1.520391 s and reported a remote CPU
watchdog read timeout at 3.156081 s; it reported no later clocksource switch.
Two kernel serial messages split rows: a mouse-enumeration message split
row zero's `final_word_3` field name, and that watchdog message split row
five's `stage0_begin_ns=2628657229` number. The extractor joins only those
exact observed fragments in its parsing view. The raw console remains
unchanged, with both messages and every byte fragment retained.

Raw consists of `console.log.gz`, `summary.txt.gz`, `build.log.gz`,
`commands.json.gz`, `compiler-qemu.txt.gz`, `derived-ranges.json.gz` and
`copy-assembly.txt.gz`, totaling 50,313 bytes. The latter is a host disassembly
of the existing copy object, a diagnostic rather than a guest trace. The
range file is derived from the committed CSV. The runner removed temporary
module/client/initramfs builds; gzip replaced text representations losslessly.
Compressed raw remains untracked and retained. This analysis and the CSV
cover the only results directory created for this prototype.

[extract.py](extract.py) verifies the complete matrix, every destination
snapshot, both file/pin histories, faults, residency, timestamp ordering and
module totals, then writes the CSV. Extraction reproduced identical CSV
bytes; compressed raw integrity, local document links and scoped whitespace
checks passed. The [lesson](../../../../../archive/lessons/faulting-mapping-copies.md#px1-mapping-copy-double-fault)
records the repeated-wait and independent-owner obligations. LS owns its index.
