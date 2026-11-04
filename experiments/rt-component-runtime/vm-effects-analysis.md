# BusyBox accounting: export publication, rollback and removal

The original Linux `vm_stat_account` now runs with the compiled runtime's
export ledger in separate native/eBPF KVM guests. All **288 source calls,
176 source observations and 65 ledger observations match**, with zero errors.
Each guest completes eight partial publication rollbacks, eight superseded
removals, eight current removals, eight refused damaged-current removals and
eight reactivations. This extends the [selected accounting component](vm-analysis.md).

Raw evidence is `results/rt-busybox-effects-20261012-01/` and `-02/`; `02`
is the passing run. Compressed inputs, compiler records, preprocessed kernel
declarations, IR, ELF objects, commands, serial output, verifier logs and guest
tables are retained. The unchanged in-place L1 image is
`.build/u-cpu-image-172/fixture-free-image/arch/x86/boot/bzImage`, SHA256
`1d1d9af62b9402bd05f1d4c7090e6010f212f22cb5dc6531be3bd82da1efae08`.
Both guests use KVM, four CPUs, 1 GiB, Linux 7.1.8 and LLVM 18.1.3. The
captured seven-stage compiler pipeline builds the C runtime, including
`effects.c` and `execution_effects.c`, into the admitted graph. The C++
controller uses libbpf to load and drive it; native runtime/source objects
execute only in the separate oracle guest. No kernel, KOperation, native-set
registration or verifier rule changes, and no whole-image batch runs.

Two export descriptors describe the statically bound mapping-add and
mapping-remove source call sites. Their targets identify the selected resident
code version; they do not grant executable authority. Preparation checks the
provider contract and records both predecessor tuples. With two source
segments parked and mapping counters live, early publication refuses. Entry
closure denies new source execution. After completion and a fresh drain, the
test corrupts the second prepared predecessor. Publication applies the first
descriptor, refuses the second with `ESTALE`, and restores the first from its
inverse. Both descriptors, the old entry binding and completed source state
survive; admission stays closed. Repreparation and a fresh scan then publish
the replacement together with both export identities.

Removing the superseded ledger preserves the new exports. Corrupting a
current descriptor's target with its owner/identity intact makes current
removal refuse before any descriptor is removed. After repair and another
scan, current removal clears both exports and the binding while leaving
admission closed. The absent-domain scan then permits publication of the
same compatible resident code against retained source objects, with a fresh
registration identity. No source-state checkpoint is restored.

[Results](vm-effects-results.csv), [source states](vm-effects-observations.csv),
[ledger states](vm-effects-ledger.csv), [timings](vm-effects-timings.csv) and
[attempts](vm-effects-attempts.csv) retain the comparison. The manager admits
at 4,370 processed instructions; the worker remains at 6,244, under the
unchanged one-million limit. Both provider ELF objects are byte-identical to
the preceding accounting switch run: these ledger operations add no source-call
instructions. Ordinary-call overhead is not separately timed. Across eight
trials, release through failed publication, rollback, retry and successful
publication has medians 62,580 ns native and 79,692 ns compiled. These clocks
include controller calls, worker joins and observation copies, and establish
no general switch-latency bound or isolated runtime cost.

Attempt `01` completes the native lifecycle but rejects the compiled manager
after 356 processed instructions: it reloads the request slot after link
preparation, and the lowered read returns an unbounded scalar at the ledger
array access. Capturing the validated slot in a C local preserves that value
across calls. Attempt `02` passes admission and the complete differential.
The runner also repeats all seven existing source-import controls.

BusyBox again performs 128 file-work cycles that generate the requests.
Each guest's targeted trace observes 6,538 native accounting calls during
that actual workload. The tested source objects are private; **zero live
kernel functions are replaced**. The function performs no Linux callback,
timer or work registration. This is export-descriptor lifecycle coverage,
not source registration discovery, queued-effect handover, executable
retirement, `mm_struct` relayout or general execution/reference discovery.
The two compiled graphs remain resident, and independent loading after
handover and actual BusyBox syscall routing remain open. WK's current
[closure census](../../archive/history/wk-runs/wk-busybox-coverage-20261012.md)
reports 53 of 1,012 traced functions; this test adds no replacement-share gain.
