# A queued experiment worker vanished without an exit record

A detached worker that disappears without recording its phase and exit status leaves no basis for deciding which work completed or why it stopped. A queued or prepared experiment cannot become execution evidence through a resumed report.

## What happened

On 2026-10-06 [4b8b168e](https://github.com/eunomia-bpf/ebpfos/commit/4b8b168e) and the [c850 durable-worker record](../history/m2-busybox-unified-rounds.md) retain the earlier 1,017-root/a402 worker's disappearance while queued, with no exit marker. Cause was explicitly unestablished; no function compilation or new guest result was claimed. Actual preparation diagnostics and interruption record remained in `results/m2-unified-a402-20261006.tar.gz`.

The replacement `run-pin-round.py` recorded argv arrays, persistent phase PIDs and exit codes, and resumed completed phases. Its detached worker survived the tool session; native and measurement phases exited zero. A host failure/resume check recorded exit seven then zero and skipped the already completed phase. Raw new pin evidence: `results/m2-repin-c850-20261006.tar.gz`. Those host checks validate orchestration, not kernel execution or complete source compilation.

A second October 6 recurrence appears in the [whole October 6 handoff at e41132cd](https://github.com/eunomia-bpf/ebpfos/blob/e41132cd53e5b8c04962ceeb1c65b7b3853d5af9/experiments/m2-busybox-set/REPIN.md): the 3206638d recipe prepared U's argument-write contracts, but old queued processes ended without final phase statuses. Their logs/state were preserved and bootstrap restarted. The [stopped-round handoff at de8da77e](https://github.com/eunomia-bpf/ebpfos/blob/de8da77e66e094747dd23ad4817bcf9ba948a68f/experiments/m2-busybox-set/REPIN.md) records absent driver/bootstrap PIDs and no completed current-pin bootstrap or composed round when b186a217 stopped the rollout. Raw partial state: results/m2-unified-2d3e88d-3206-20261006.tar.gz. Its separate unchanged-object reload did finish: all 839 prior objects parsed, 25 admitted, 107 BTF failures and 707 verifier failures, with QEMU zero/F_GUEST_END and no pending/recovered cases. That reload had zero first-outcome changes against its same-image control and was explicitly not composition on the new 1,012-root cohort; the completed headline remained 23 running on the earlier 1,020-root e8e cohort.

## Root cause

The stopping cause remains unknown. The observed reporting failure was absence of durable phase completion/exit evidence; attributing the disappearance to memory pressure, session teardown or the compiler would be an unsupported inference.

The later records establish missing final phase outcomes and absent processes, without identifying why they stopped. Successful preparation and the separate completed reload do not explain the stopped bootstrap. Resource queues/caps changed during this interval; attributing the disappearance to them would be an unsupported inference. [whole October 6 handoff at e41132cd](https://github.com/eunomia-bpf/ebpfos/blob/e41132cd53e5b8c04962ceeb1c65b7b3853d5af9/experiments/m2-busybox-set/REPIN.md), [stopped-round handoff at de8da77e](https://github.com/eunomia-bpf/ebpfos/blob/de8da77e66e094747dd23ad4817bcf9ba948a68f/experiments/m2-busybox-set/REPIN.md).

## Options and trade-offs

Restarting everything is simple but repeats expensive builds and can overwrite completed evidence. Durable small phase records permit bounded resume with little storage and orchestration effort. Treating an existing output directory or a vanished PID as success is invalid. Retry must preserve failed diagnostics and cannot grant stock admission or Linux correctness. This is compatible with Python orchestration around the C++ compiler and [Design Measurement](../../docs/design.md); it has no demonstrated runtime-performance effect.

Preserving the partial phase record permits later diagnosis without repeating source extraction or inventing completion. Restarting bootstrap costs build/load work and requires its own final outcomes. The unchanged-byte reload cheaply tested launcher behavior but could not test newly compiled Linux bodies or complete source closure; its equal verdicts also establish no performance gain from removing resource queues. Stock semantics stay unchanged. [whole October 6 handoff at e41132cd](https://github.com/eunomia-bpf/ebpfos/blob/e41132cd53e5b8c04962ceeb1c65b7b3853d5af9/experiments/m2-busybox-set/REPIN.md), [stopped-round handoff at de8da77e](https://github.com/eunomia-bpf/ebpfos/blob/de8da77e66e094747dd23ad4817bcf9ba948a68f/experiments/m2-busybox-set/REPIN.md), [Design Compilation and Measurement](../../docs/design.md).

## Decision and rule location

The historical worker retained phase outcomes and reused completed phases. [AGENTS.md Execution evidence](../../AGENTS.md) owns real guest/raw result claims; [implementation.md](../../docs/implementation.md) owns current work. The phase-recording repair was checked; the original disappearance's cause is **unknown**.

The stopped round remained incomplete and its raw archive was retained. Completed earlier-cohort and unchanged-object results stayed separately labeled under [AGENTS.md Execution evidence](../../AGENTS.md) and [Design Measurement](../../docs/design.md). The later stopping cause remains unknown; no current-pin execution credit follows. [stopped-round handoff at de8da77e](https://github.com/eunomia-bpf/ebpfos/blob/de8da77e66e094747dd23ad4817bcf9ba948a68f/experiments/m2-busybox-set/REPIN.md).

## Notice it early

Check that every phase records its actual command, start and final exit outcome. Resume a deliberate host failure and verify completed work stays completed while failed work remains visibly failed until retried.

Check the final exit record for each actual bootstrap/measurement process, rather than inferring completion from prepared contracts or an independently successful reload. Keep the last completed source cohort visible while a replacement is incomplete. [whole October 6 handoff at e41132cd](https://github.com/eunomia-bpf/ebpfos/blob/e41132cd53e5b8c04962ceeb1c65b7b3853d5af9/experiments/m2-busybox-set/REPIN.md), [stopped-round handoff at de8da77e](https://github.com/eunomia-bpf/ebpfos/blob/de8da77e66e094747dd23ad4817bcf9ba948a68f/experiments/m2-busybox-set/REPIN.md).

## GCD stock-transfer interruption, 2026-10-11

The [GCD prototype](../../experiments/proto/archive/loops/gcd-source-bound/analysis.md) completes
its corrected native comparison and begins transferring five stock loader
outputs. Its runner and guest disappear before the completion marker; no exit
record or starting OOM-counter baseline identifies the cause. The partial
serial stream yields three complete JSON load records, only two with complete
verifier logs. An earlier success record without its named-check log does not
replace the final independent proof record.

Recovery reloads only the five saved objects, retaining the failed transport
and corrected native data. The new stock guest completes its transfer with two
named root admissions and all three arithmetic helpers independently safe in
the combined object. Raw `results/proto-gcd-source-bound-20261011/` retains both
streams, recoverable members, disappearance observation and resumed transport;
adjacent attempts and partial-stock CSVs keep their separate scopes. The cause
stays unconfirmed. Saving completed phase data allows focused recovery without
rerunning an already passing native comparison or hiding the interruption.

The [U wave22 C/E class and CSVs](../archive/experiments/u-imports/wave22-20261027/analysis.md) retain another disappeared preparation worker without an exit record. Both five-object plain controls completed; no load record or KVM launch existed. The process snapshot and cumulative OOM count do not establish its stopping cause. Archive the interrupted directory and keep those ten control facts, then resume only the two tagged groups in a detached worker with command/start/PID and final phase exits. The resumed worker is independently observed with PPID 1 and completes all five phases; only its two actual KVM guests supply the twenty load outcomes. Their five new prototype failures are verifier evidence, whereas the original worker loss is not.
