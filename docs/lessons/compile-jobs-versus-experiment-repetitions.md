# Several compile jobs were one experiment, not several repetitions

A count of work items within one prepared run is not the number of times setup, activation or the whole workload was independently repeated. Conflating these units overstates evidence and can understate variation.

## What happened

The 2026-06-16 [bulk W4 ledger design and result](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-16-w4-bulk-workload-ledger-integration.md) explicitly rejected treating twenty compile jobs as twenty release samples: they belonged to one attached compile witness. It retained that smoke result separately from twenty setup/update repetitions and later added the actual repeated macrobench. Raw `results/phase1/20260616T-w4-ccache-bulk-policy-compile-smoke-v1/` and `results/phase1/20260616T-w4-ccache-bulk-policy-macrobench-release-v1/`. The rejection is a documented accounting correction, not a newly discovered fabricated run. Twenty repetitions inside a guest also do not establish twenty independent guest boots.

The [June 15 repetition implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-15-c2-setup-update-release-repetition-implementation.md) had already separated row count from unique sample IDs. Generic setup/update initially had one sample despite other benchmark repetitions; the repair executed new setup/source-update environments and repeated actual map writes, reaching 20 unique samples under `results/phase1/20260615T-full-phase1-c2-release-sample-v1/`. Duplicate sample IDs were a review-identified accounting hazard, not a reported fabricated run. Even that repaired sample budget left C2 unsupported because workload-equivalent costs and comparison thresholds were missing.

## Root cause

The job count and repetition count referred to different units and differently shared setup state. The report names that distinction; correlated uncertainty across shared state is an inference.

## Options and trade-offs

One large run cheaply demonstrates many outputs but samples one preparation. Repeating actual setup costs more execution time and captures its variation. Repeated independent boots with matched conditions cost still more and expose guest-level variation. Resampling or duplicating a saved row creates no new execution. Report each unit separately; stock verifier admission remains per actual object/closure, and current Linux performance evidence needs the declared comparison unit without altering semantics.

## Decision and rule location

The historical ledger kept job count, smoke status and setup repetitions separate. [AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement/P6](../design.md) own honest scope and performance. No end-state speed claim followed.

## Notice it early

For each reported sample, identify which preparation, activation, process and guest it shares with others. Keep per-job work counts separate from the number of complete experimental repetitions.
