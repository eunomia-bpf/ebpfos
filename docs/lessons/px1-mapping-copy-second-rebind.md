# A second fault retry can use a new mapping while its callback keeps the old owner

A sleeping fault callback's file pin can preserve its original owner while
later address retry reads bytes from a replacement mapping. Treating either
the pin or returned copy progress as a snapshot of one owner loses Linux's
observable stores and lookup behavior. [Native control](../../experiments/proto/archive/process-versions/mapping-copy-second-rebind/README.md).

## What happened

On 2026-10-10, [485fe36f](https://github.com/eunomia-bpf/ebpfos/commit/485fe36febac1e156be4ca267d5efc29ac9bb7f7)
published the two-sleep rebinding control below.

The [second-rebind prototype](../../experiments/proto/archive/process-versions/mapping-copy-second-rebind/README.md)
ran 56 real KVM cases. Original page-one and later page-zero recovery
callbacks each pinned their file, dropped mmap's read lock and slept. During
the second sleep the client removed both remaining original mappings and
replaced just page zero with a new file and different layout. Page one
remained a hole. The second callback's original pin was its reader file's
sole reference. Both entered callbacks nevertheless resumed against their
original reader and page magic in every case.

Later address retry used the replacement. Every final prefix contained
`prefix - destination offset` original bytes followed by `offset` replacement
bytes; the native copy returned 64 uncopied bytes. Of 224 prefix bytes read
from replacements, 112 overwrote original bytes already stored before the
sleeps and 112 filled previously untouched sentinels. All blocked snapshots
were identical until the second release. Ordinary copies padded 64 zeroes;
underscored copies retained 64 sentinels. Outside-range guards were intact.

Nonresident replacements caused 28 new-layout native fault entries with
flags 2612, including TRIED. Original sleeping entries had flags 2580 without
TRIED. Prefaulted replacements instead had 28 earlier user faults with flags
2644, and no later native callback; both modes produced identical copy bytes.
Fault flags describe the current fault context, not the owner or component
version. A normal replacement fault method must handle the valid retry
context; the fixture's sleeping-only preconditions do not apply to it.
Verification reads added no faults.

All 112 objects, 336 pages, 224 VMA opens/closes and 112 explicit pins
balanced. Replacement mmap syscalls took 2.94–93.12 µs. Bulk-copy ioctls
took 20.334040–23.071410 ms, including two deliberate 10-ms waits. Timing
outliers and clocksource/TSC notices remain in the evidence. ERMS/FSRM were
absent; other CPU copy paths and signals were untested.

Native writers and module references retained code/data. The callback end
markers precede fput/return and are not code-quiescence proofs. No component
switch, per-process kernel or BTF migration ran. The
[analysis and adjacent CSV](../../experiments/proto/archive/process-versions/mapping-copy-second-rebind/analysis.md)
cite `results/px1-mapping-copy-second-rebind-20261010a/`; compressed raw is
retained, including six exact serial insertions joined only in the extractor's
parsing view. LS maintains the lesson index.

## Root cause

A file pin keeps an entered callback's owner valid; it does not freeze the
user buffer's virtual address binding. The new mapping neither retained nor
migrated the old owner. The measured owners, flags and complete buffers
establish the mixed prefix; attributing the byte-tail path to particular
instructions is inferred from Linux source and host disassembly, without
a guest instruction trace. [Source explanation and limits](../../experiments/proto/archive/process-versions/mapping-copy-second-rebind/analysis.md).

## Options and trade-offs

Preserving the original pin keeps the entered method safe and permits Linux's
current-address retry, at retained-owner and continuation-state cost. It
does not determine subsequent bytes. Pinning or copying the entire user
buffer would simplify one-owner reasoning but change this observed unstable
buffer behavior and add work. Selecting methods from a task view after the
wait would also lose the entered file's actual owner. Replaying the whole
copy from the start could repeat already visible stores. [Measured snapshots](../../experiments/proto/archive/process-versions/mapping-copy-second-rebind/analysis.md),
[design P4/P5/P7](../design.md).

An entry-level compiled restart must preserve prior stores, partial progress,
the entered owner and legal current-address lookup across both waits. That
requires compiler/runtime analysis and may retain old resources, while
source effects and context rules still need static admission. It remains
an obligation: native module references kept code resident here, no BPF
was loaded, and the two intentional 10-ms waits are not switching overhead.
Cold/prefaulted replacement paths show why equal output bytes do not imply
equal callback histories. [Analysis and 56-row CSV](../../experiments/proto/archive/process-versions/mapping-copy-second-rebind/analysis.md).

## Decision and rule location

No compiled switching rule was implemented. [Design Safety and per-process
object operations](../design.md) owns original-call epochs, waits and owner
binding; [user-copy idiom](../idioms/user-copies.md) owns source progress and
stores. The [prototype](../../experiments/proto/archive/process-versions/mapping-copy-second-rebind/README.md)
retains the measured native obligation without claiming migration, retirement
or stock admission. [Implementation order](../implementation.md) keeps
switching work deferred behind the core.

## Notice it early

Track each entered owner/pin and each later address lookup independently.
Capture destination snapshots before both releases and after rebinding,
not only final counts. Compare cold and prefaulted replacements, pin balance,
TRIED/USER context and actual callback-return boundaries. Preserve exact
serial repairs in a parsing view beside original raw and retain timing
outliers; neither end counters nor elapsed sleep prove code quiescence.
[Observed extraction and checks](../../experiments/proto/archive/process-versions/mapping-copy-second-rebind/analysis.md).

## Related lessons

[Two independent fault pins](px1-mapping-copy-double-fault.md), [prefix refault](px1-mapping-copy-prefix-refault.md),
[address retry versus migration](retry-byte-address-versus-field-migration.md), [stored events versus final values](store-event-versus-final-value.md).
