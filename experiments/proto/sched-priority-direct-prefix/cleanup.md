# PX2 raw-output retirement, 2026-10-15

The operator requested deletion because compressing already-compressed outputs
had not relieved shared-disk pressure. The current measurement was committed
and pushed first as55805631eee0f73d3c036347c676c74d143f6267. Then 19 own
result directories/archives were physically deleted, freeing 6,296,944,640 allocated
bytes (5.86 GiB). No own `.build` trees remained.

[Retirement list](retirement.csv) identifies every removed path, its already
pushed analysis and CSV, and the pushed commit inspected before deletion.
No uncited result, other lane's output, canonical IR, BTF or kernel image was
removed. Open file readers and working directories were checked immediately
before each deletion. Committed sources, analyses and small CSVs remain.
Older reports' archive-retention descriptions are historical; the archives in
this list no longer exist. Replay now requires regenerating those artifacts.

The current result `results/proto-sched-priority-direct-prefix-20261015-01/`
is retained only while its code-generation comparison reads the executed JIT
dumps and derived LLVM files. The prior archive needed to seed this run was
already read; all required current inputs are present in its work directory.
It is no longer a live dependency. This cleanup freed actual raw payloads;
it did not merely recompress them.
