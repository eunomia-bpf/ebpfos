# m2-unified-6531-follow-20261006.tar.gz

Recorded 2026-10-10 from `results/m2-unified-6531-follow-20261006.tar.gz`. Run date 2026-10-06 (name); workstream M2; stored allocation 1,904,640 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/m2-busybox-unified-rounds.md](../../../docs/history/m2-busybox-unified-rounds.md):

> R is already preparing the same published1,006/6531 cohort with C++db39f5fc
> and native metadata498d8caf. M2 reuses that production pipeline instead of
> starting another kernel/function build. The detached M2 consumer snapshots
> the requested cohort immediately,waits for producer round-summary.json,
> then freezes exact objects and raw stock/composed logs,then replays the
> existing canonical reporter with those frozen inputs. Own objects stay
> under .build,raw under results/m2-unified-6531-follow-20261006/.

Recorded command/input/tool observations:

- `m2-unified-6531-follow-20261006/snapshot/composed/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Tue Oct  6 12:11:06 UTC 2026
- `m2-unified-6531-follow-20261006/snapshot/composed/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Tue Oct  6 12:11:06 UTC 2026
- `m2-unified-6531-follow-20261006/snapshot/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Tue Oct  6 12:11:06 UTC 2026

Observed results (source statements, including failed attempts):

- `m2-unified-6531-follow-20261006/previous-round-comparison.tsv`: counts.old_failure.native_kfunc_permission=253
- `m2-unified-6531-follow-20261006/previous-round-comparison.tsv`: counts.old_failure.error: invalid operand in inline asm: 'shrl $$12,${0:k}=4
- `m2-unified-6531-follow-20261006/driver.log`: waiting for /workspaces/repository/results/r-unified-6531-20261006/round-summary.json
- `m2-unified-6531-follow-20261006/native-image.json`: stock_admitted=22
- `m2-unified-6531-follow-20261006/previous-round-comparison.tsv`: rows=979
- `m2-unified-6531-follow-20261006/validation.json`: first_stage_counts.extract=11
- `m2-unified-6531-follow-20261006/validation.json`: first_stage_counts.lower=4
- `m2-unified-6531-follow-20261006/validation.json`: first_stage_counts.workload=1

The extract contains 23,856 observation/field/table rows from 824 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 840 regular files and read 837 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [m2-unified-6531-follow-20261006.tar.gz.001.csv](m2-unified-6531-follow-20261006.tar.gz.001.csv), [m2-unified-6531-follow-20261006.tar.gz.002.csv](m2-unified-6531-follow-20261006.tar.gz.002.csv), [m2-unified-6531-follow-20261006.tar.gz.003.csv](m2-unified-6531-follow-20261006.tar.gz.003.csv).
