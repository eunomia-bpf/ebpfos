# PX2 raw-output retirement, 2026-10-15

The operator requested deletion because already-compressed raw outputs still
occupied the shared disk. The measurement was committed and pushed first as
55805631eee0f73d3c036347c676c74d143f6267. Then 19 older owned result directories
and archives were physically deleted. That removal record was pushed as
8529f7d25685dc5c0ac6bb27fc37c84d019ee37a. The current run remained while machine
code and LLVM files were read for the active attribution work.

The completed attribution and tightened recognizer were then pushed as
4f73cbf6b1135acb4080d48af429e85016839114. With no remaining readers, the current
raw run was also deleted. In total, 20 owned results freed 7,123,447,808
allocated bytes (6.63 GiB). No owned `.build` trees remain.

[Retirement list](retirement.csv) gives each removed path, its already-pushed
analysis and CSV, and the pushed commit checked before deletion. Open file
readers and working directories were checked before removal. No uncited run,
other workstream's output, canonical IR, BTF or original image was removed. The
shared disk's larger overall reduction includes other workstreams' cleanup.

Committed sources, analyses and CSVs remain. Earlier archive-retention text
is historical: all listed raw directories/archives, including this run and
its recovered derived inputs, are gone. Fresh execution/replay requires
regenerating those artifacts. There are no retained raw inputs for a finished
run and no active PX2 guest.
