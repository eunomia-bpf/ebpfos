# Native-wave terminal input sharing

Raw: `results/wk-20261012T212637Z-terminal-input-links/`. [CSV extract](wk-20261012T212637Z-terminal-input-links.csv).

The sole whole-image native-import wave has 2,615 completed emitted
terminal rows with 5,230 captured unit/object paths occupying
613,355,520 allocated bytes. Compilation and KVM admission/closure
remain pending. Disk measures 84.36%.

The existing [terminal-row boundary](wk-20261012T163930Z-terminal-input-links.md)
protects these closed outputs: compiler writes and CAS saves precede row
publication, and later compiled-call discovery leaves the output bytes unchanged.
After this inventory and CSV are pushed, the existing helper may atomically
replace only this captured subset by equal existing compressed P9 blobs. Recheck
terminal IDs and captured metadata before replacement, and read back every
linked body against its content address afterward. Missing or invalid blobs
retain their original files. Active and unfinished files remain separate.
No canonical IR, BTF or image is copied, and no compiler or verifier verdict
is added by this storage operation. The live cache lease remains in use.

State: **shared after pushed inventory**. All 5,230 selected paths reference
existing compressed P9 blobs and pass a second complete decoded content-address
readback; no input is missing or invalid. Captured allocation is 613,355,520
bytes and retained links occupy 21,422,080 bytes, a snapshot difference of
591,933,440 bytes. Disk separately measures 84.23% while shared
writers and the full compiler continue.

The first sharing script fails its final assertion comparing that snapshot
difference with the helper's operation counter, after all links and initial
readbacks have completed. The exact helper counter was not saved before the
assertion; its discrepancy's cause is unestablished. The snapshot difference
is not claimed as exact bytes reclaimed during the operation. The independent
readback above confirms all selected inputs; it neither repeats sharing nor
changes compiler/verifier work. The failed script and audited outcome remain
compressed until this outcome analysis and CSV are pushed, then unused raw may
retire. Active shared inputs and the cache lease remain.
