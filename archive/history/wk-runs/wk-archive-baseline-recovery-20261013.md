# Resume the completed compilation after baseline lookup failed

Raw: `results/wk-20261013T025513Z/batch-failure.json.gz`,
`archive-baseline-recovery.json.gz`, the three `archive-baseline-controls-*.log.gz`
logs and compressed source snapshots. [CSV](wk-archive-baseline-recovery-20261013.csv).
The stopped fresh attempt retains `results/wk-20261013T042431Z/abandoned.json.gz`
and its separate analysis/extract.

All 21,602 inventory outcomes had joined when baseline lookup raised
`wk-20261013T021653Z: retained summary missing`. That retained archive contains
an abandoned preparation attempt's identity/failure/abandonment records and no
completed summary. It is valid incomplete evidence, not a completed baseline.
The reader now skips archives without summaries; malformed archive/JSON reads
still propagate normally. A regression retains a real abandoned tar archive
beside a completed baseline and confirms the baseline and compiler delta.

The watcher's old failure path started a newer compiler build (`042431Z`). WK
stopped its owned process group before per-function compilation or KVM, retained
the abandonment evidence, and resumed the original `025513Z` compilation.
Production recovery now selects `--resume` after a completed emitted-call join,
instead of starting a new whole wave after a reporting repair. It preserves the
matching saved measurement driver, compiler artifacts, cache context and used
blob pins. The cumulative cache clock includes the interruption and recovery
pause; it does not describe uninterrupted execution or an isolated speedup.

All **106 host controls pass**. They cover the abandoned-history baseline,
watcher's resume choice, retained frozen driver/compiler, prior cache counters
and records, and active-use pins. An earlier 104-test run tested the baseline
repair; the 105-test run added frozen resume, and the 106-test run adds the
watcher regression. These are host controls with mocked guest actions, not new
KVM verdicts.

The launch receipt records PID 3940374 and unchanged hashes for all 34 actual
compiler/loader/driver artifacts. Recipe `80d5401cc09f`, image `11d33b167c3e`,
four CPUs, 4096 MiB and verifier limits remain fixed. The pending 116-registration
image is still a next-boundary selection. Own-body and BusyBox deltas remain
pending KVM and the full named-verdict audit.

`archive-baseline-compilation-readback.json.gz` independently joins the saved
terminal rows to the original source names: 18,438 originals and 537 auxiliaries
compiled, 18,975 total, over 21,602 inventory rows. This is completed host
compilation; it does not advance the admission or closure headlines.
