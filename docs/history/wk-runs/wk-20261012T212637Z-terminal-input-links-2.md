# Further native-wave terminal input sharing

Raw: `results/wk-20261012T212637Z-terminal-input-links-2/`. [CSV extract](wk-20261012T212637Z-terminal-input-links-2.csv).

The active whole-image compiler has 1,956 further completed emitted rows
with 3,912 captured unit/object paths and 794,161,152
captured allocated bytes. Earlier shared inputs are excluded. Compilation,
KVM admission and closure remain pending; disk measures 84.85%.

The existing [terminal-row boundary](wk-20261012T163930Z-terminal-input-links.md)
applies. After this inventory and CSV are pushed, the existing helper may share
only these closed inputs with equal existing compressed P9 blobs. Recheck each
terminal ID and file size/mtime, preserve unfinished inputs and the cache lease,
and verify every linked body by its content address. No canonical input is copied
and no compiler or verifier call is added.

State: **shared after pushed inventory**. All 3,912 selected inputs
reference existing compressed P9 blobs, with zero missing or invalid blobs;
all 3,912 decoded content-address readbacks pass. The helper's
saved per-path allocation counter is 778,276,864 bytes. The separate
captured-allocation minus retained-link snapshot is
778,137,600 bytes, differing by
139,264 bytes; these snapshots are not asserted equal.
The discrepancy's cause remains unestablished, and shared-volume disk change
is not attributed solely to this operation. Disk measures 84.37%.

`operation.json.gz` saves the helper counter before later diagnostics;
`outcome.json.gz` retains the complete readback. This applies the prior
accounting lesson without a repeated assertion failure. Unused raw may retire
only after this outcome analysis and CSV are pushed; active input paths and
the cache lease remain.
