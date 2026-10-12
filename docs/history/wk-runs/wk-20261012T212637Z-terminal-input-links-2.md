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

State: **selected; sharing pending**. Retain the outcome before diagnostic
assertions; report captured allocation and actual operation counters separately,
as learned in the [prior sharing audit](wk-20261012T212637Z-terminal-input-links.md).
Unused raw waits for the pushed outcome analysis and CSV.
