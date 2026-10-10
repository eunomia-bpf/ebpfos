# WK cache recovery and timing controls, October 10

These controls support the P9 batch repairs. The adjacent
[CSV extract](2026-10-10-wk-cache-controls.csv) contains measured counts and
times; the complete logs remain compressed in the cited raw directories.

`results/wk-cache-hash-lock-20261010/` ran a host concurrency regression:
the retained global-lock implementation failed one assertion, while the
independent-input implementation passed. This establishes concurrent reads
and exact digest reuse, not a whole-image speedup or Linux execution.

`results/wk-uart-transport-20261010/` ran two actual KVM UART transport
controls using the canonical image, four CPUs, 512 MiB memory and the same
262,144 payload bytes. The default 115,200 baudbase transported the payload
in 25.402 seconds, versus 36.808 seconds at 1,843,200. Both decoded payloads
matched. A prior automatic serial-routing attempt timed out and remains
compressed beside the successful explicit-stdio controls. No BPF load or
entry ran; the measurement did not justify changing the batch's serial clock.

`results/wk-20261010T033216Z/` was the frozen whole-image single-plugin
trial after `001808`: only the actual prior `loop-counts.so` artifact replaced
its baseline counterpart. It stopped at 21,321 of 21,322 compile rows when
`putname`'s generated types-output cache blob contained zero bytes. Its
728.401-second cache clock is incomplete compilation time; it provides no
completed preparation, KVM verdict, admission delta or end-to-end timing.
The truncation's cause is unknown. The interrupted queue marker is retained
as `single-pass-benchmark.first-interrupted.json`; a fresh comparison follows
the active canonical batch, with a separately started timer.

`results/wk-cache-faults-20261010/` retains the invalid bytes, observation,
actual repair source and host regression logs. Restoring the old driver
record produced identical SHA256 bytes with mode 0755 and successfully ran
`--help` without a compiler call. The frozen `putname` control executed only
its types stage, reused the other stages, and compiled in 1.958 seconds.
The repaired compile checkpoint has 21,322 rows and 14,077 emitted bodies;
all admission fields remain unmeasured. The compressed
`wk-20261010T033216Z/compile-checkpoint.jsonl.gz` preserves every row.
After this analysis and extract were pushed in `dcc9204f`, compaction retained
the compiler logs and rows in gzip-member ZIPs, then discarded the abandoned
trial's generated objects, units and build scratch. The cleanup removed
2,670,581,665 bytes of object/unit payload; the checkpoint is 1,216,795
compressed bytes. Its control and result are
`results/wk-cache-faults-20261010/compact-interrupted.py.gz` and
`interrupted-compaction.json.gz`. The 329.414-second operational clock includes
waiting for evidence publication; it is not incremental compilation timing.
This is diagnostic compilation, not admission.

The same executable-mode defect stopped warm build attempts under
`results/wk-20261010T034428Z/`, `wk-20261010T034830Z/`,
`wk-20261010T034940Z/`, `wk-20261010T035055Z/`,
`wk-20261010T035138Z/`, `wk-20261010T035245Z/`, and
`wk-20261010T035406Z/`. Their compressed build logs and cache manifests remain;
none is a completed whole-image result. The failure excerpt is retained in
the cache-fault control. The repaired sole watcher continues `035509`.

All 81 WK host tests passed after output recovery, mode restoration and
interrupted replay reporting. These tests are diagnostics. Stock Linux
`2d3e88d9f`, its verifier limits, real callee loading and cache verdict
identities remain those of the actual KVM batch; no entry-execution claim
is added by these controls. The completed `001808` counts remain
13,851 compiled, 2,813 own-body admitted and 2,605 closure-complete originals.
