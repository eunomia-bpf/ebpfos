# A second fault retry can use a new mapping while its callback keeps the old owner

The [second-rebind prototype](../../experiments/proto/mapping-copy-second-rebind/README.md)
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

A file pin keeps an entered callback's owner valid; it does not freeze the
user buffer's virtual address binding. The new mapping neither retained nor
migrated the old owner. An entry-level restart must preserve prior stores,
partial progress and current address lookup as Linux does. It cannot assume
that all bytes in a user copy belong to one initial mapping or that an
owner's safe callback resumption determines later source bytes. This exposes
a semantic obligation, not a tested component restart implementation.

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
[analysis and adjacent CSV](../../experiments/proto/mapping-copy-second-rebind/analysis.md)
cite `results/px1-mapping-copy-second-rebind-20261010a/`; compressed raw is
retained, including six exact serial insertions joined only in the extractor's
parsing view. LS maintains the lesson index.
