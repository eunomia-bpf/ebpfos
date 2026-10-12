# WK published archive retirement

Raw inventory: `results/wk-20261012T082200Z/disk-retention/archived-raw-inventory.json.gz`; [CSV](wk-20261012T082200Z-archived-raw-retirement.csv) lists 132 owned archived raw outputs totaling 1,121,537,354 bytes. Each has a pushed analysis citing the raw root and a pushed adjacent small CSV. The inventory excludes the consumed `wk-history.tar.gz` comparison bundle. Compressed P9 records hold compiler/preparation/verdict payloads independently; the only origin-file cache read is a direct compressed serial command, which cannot read these tar archives.

Retirement will delete these redundant archives after this inventory is pushed, preserving current full/scoped inputs and historical comparison metadata. This is host storage bookkeeping, with no compiler or verifier verdict changes. Existing analyses keep historical citations; retired deep diagnostics become unavailable. Actual deletion is pending.
