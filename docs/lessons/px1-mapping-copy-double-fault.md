# One copy can enter two separately sleeping callbacks

The [double-fault prototype](../../experiments/proto/mapping-copy-double-fault/README.md)
ran 56 real KVM cases. Page one's fault pinned the original file, dropped
mmap's read lock and slept. Main removed that page and discarded page zero's
translation. After the first callback returned VM_FAULT_RETRY, native copy
recovery entered a new page-zero callback. That callback took its own file
pin, unlocked and slept. Main removed page zero alone or both remaining
mappings before its wake. Both callbacks resumed against the original reader
and page magic in every case.

When both remaining mappings were removed, the second pin was the reader
file's sole reference. There were no VMAs, yet the original endpoint remained
valid until that pin was put. With page two retained, its VMA supplied a
second file reference and the endpoint remained alive until final cleanup.
One completed callback does not end the containing copy or prevent later
original callback entries. Every separately entered wait needs the lifetime
reference its own source contract requires; an earlier callback's pin cannot
stand in for it.

The file pin protects the entered callback's owner, not the source virtual
address. Removing page zero during its sleep made recovery fail there too:
every copy returned `64 + destination offset` uncopied bytes, reporting
`prefix - offset` copied. First- and second-sleep destination snapshots were
identical. Ordinary 8-byte-prefix copies erased 56 already stored bytes with
zero padding; underscored copies retained 56 already stored bytes beyond
reported progress. Other guards were intact. An entry-level restart of this
copy must account for prior destination stores and reported progress, rather
than assume that a sleeping recovery callback has made no visible changes.
This is an obligation exposed by native behavior, not a tested restart design.

Both native callback entries had flags 2580, without USER or TRIED; initial
user prefaults had flags 2644. The new fault entry came from byte recovery
after the original word-copy fault. ERMS/FSRM were absent. No signals or
other copy paths were tested. Second-unmap bodies took 4.65–27.37 µs;
20.369390–21.126330-ms copy ioctls include two deliberate 10-ms waits.
All 56 objects, 168 pages, 168 VMA opens/closes and 112 explicit pins balanced.

Native writer/module owners kept code and allocation resident. Recorded
callback completion precedes fput/return and is not proof of machine-code
quiescence. No component switch or retirement was performed. The
[analysis and adjacent CSV](../../experiments/proto/mapping-copy-double-fault/analysis.md)
cite `results/px1-mapping-copy-double-fault-20261010a/`; compressed raw is
retained, including both exact serial insertions joined only in the
extractor's parsing view. LS maintains the lesson index.
