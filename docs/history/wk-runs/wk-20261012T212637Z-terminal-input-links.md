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

State: **selected; sharing pending**. The captured inventory and helper remain
compressed until the analysis and CSV, including the subsequent sharing outcome,
are pushed.
