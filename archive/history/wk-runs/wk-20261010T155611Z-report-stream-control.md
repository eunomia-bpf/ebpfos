# WK: stream saved verdicts during report refresh

Raw: `results/wk-20261010T155611Z/report-stream-control/`; inputs are the complete saved stock KVM results in `results/wk-20261010T155611Z/`. [Key clocks, memory, outcomes and equality CSV](wk-20261010T155611Z-report-stream-control.csv). This sequential host control invokes **zero compiler and zero KVM calls**. The source run is the prior-plugin diagnostic replay; this is no new admission delta or entry execution.

Report refresh still retained every decoded load in an archive after the audit reader had already been repaired. It now shares the audit's complete-triplet stream reader in `retention.py`, applying the existing parser to each complete record and releasing its payload before the next record. Incomplete killed-loader output still cannot replace a completed retry. Named global successes in a failed overall load retain their existing attribution. The gzip stream is drained beyond tar end, so a damaged trailing footer fails before publishing evidence.

Both arms read **all 21,309 published rows**: 20,965 originals and 344 auxiliary functions, including the full dependency arrays. No projected row input is used. All **14,075 complete loads** from four raw archives, their 42,225 selected JSON/verifier/libbpf members and **2,901,101,657 decoded payload bytes** match by normalized ID/kind, byte count and content hash. Full row-dictionary hash manifests, decoded-record manifests and the complete serialized named evidence compare byte-for-byte after decompression. All **5,905 named evidence records** and the rederived closure set agree. Both reproduce **13,932 compiled / 2,909 own-body admitted / 2,695 closure-complete** for originals. Retired BPF load objects are absent; this is a saved-log/report equivalence check, not a fresh object-body byte audit or a proof of execution.

| Host measurement | Previous reader | Streaming reader |
|---|---:|---:|
| Input table read (s) | 13.936238 | 11.261853 |
| Report refresh (s) | 145.409608 | 152.757759 |
| Complete instrumented control (s) | 170.164704 | 171.886490 |
| Peak RSS (KiB) | 7511824 | 2096412 |

Peak complete-process RSS drops **5.165 GiB**. The control also loads and hashes full rows, counts/hashes raw members, writes compressed manifests and reads named evidence; its clock is not a normal full report or incremental rerun clock. One sequential pair amid active compiler/other workstreams' work does not establish causal speedup or typical changed-rule latency. The completed single-plugin replay remains **25.34 minutes** and the few-minute target remains unmet. The unchanged canonical STATUS is still 13,932 / 2,904 / 2,696; current-source `162136` continues separately.

All **116 WK host tests pass in 1.498s**, including the new interleaved failed-load named-success control, corrupt data beyond tar EOF, existing incomplete retry handling and concatenated gzip boundaries. These are host diagnostics. `control.py.gz`, the before/after report/audit/retention source files, per-arm logs, full row-hash/member manifests, named evidence and `comparison.json.gz` retain the calculation. Tests and publication source are also compressed under this raw directory. No canonical IR/BTF/image is copied. Raw remains until this analysis and CSV are pushed, and the ordinary latest-two-full-run retention applies to its parent run. The recurring archive-memory lesson is updated in the same implementation commit.
