# Old scoped build retention

Raw: `results/wk-20261012T032234Z/old-hub-build-retention/`; compressed tools/sources in `results/wk-hubs-20261012T005948538885Z/retired-build-tools.tar.gz` and `results/wk-hubs-20261012T011453314549Z/retired-build-tools.tar.gz`. [CSV extract](wk-20261012T032234Z-old-hub-build-retention.csv).

The inventory selects two inactive WK private builds and their six expanded `objects`, `units` and `load-objects` directories: 1,033,089,024 allocated file bytes. The first scoped run has a completed published analysis; the second remains an abandoned scoped receipt-failure run with its actual failure analysis. Both committed analyses and CSVs match `origin/main`, and both compressed per-function tables remain. This retirement establishes no new compiler, KVM, admission or closure result.

Small compiler tools, source snapshots and supporting files are compressed before publication and checked in a single streaming pass against their captured hashes. Canonical IR/BTF/images are excluded; transformed `.bc` modules, object files and large generated listings are disposable intermediates. Kernel/source symlinks are recorded as links without following them. Actual verdict triplets, per-function tables, receipt-failure output and the active full/hub controllers remain. The failed run is not promoted to a completed measurement by a later diagnostic audit.

State: **prepared; retirement waits for this analysis and CSV to be pushed**. The retirement script rechecks exact publication, archive integrity, inactive argv operands and the selected payload inventory before removal. No selected directory has been deleted at this checkpoint. Only the two latest completed full raw runs remain; active full output is retained separately.
