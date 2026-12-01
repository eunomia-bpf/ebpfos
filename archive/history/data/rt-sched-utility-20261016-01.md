# rt-sched-utility-20261016-01

Recorded 2026-10-10 from `results/rt-sched-utility-20261016-01`. Run date 2026-10-16 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/rt-live/utility-analysis.md](../../../experiments/rt-live/utility-analysis.md):

> Raw: `results/rt-sched-utility-20261016-01/`. Five owned four-CPU/2GB KVM
> boots comprise one separate native oracle, an initial positive/failure pair,
> and the final merged positive/failure pair. The final pair reuses that
> completed native oracle; it does not claim another native boot. The unchanged
> workload exercises fork/files/console/signals, round-robin workers and CPU
> hotplug. No whole-image batch, new timing study, kernel change, KOperation,
> verifier rule or budget increase. The borrowed image still has its historical
> 2,048-subprogram cap; this is not upstream256-budget image evidence.

Recorded command/input/tool observations:

- `rt-sched-utility-20261016-01/initial-kvm/native/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `rt-sched-utility-20261016-01/kvm/failure/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `rt-sched-utility-20261016-01/kvm/compiled/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `rt-sched-utility-20261016-01/initial-kvm/native/summary.json.gz`: load_failures=0
- `rt-sched-utility-20261016-01/initial-kvm/native/summary.json.gz`: cold_failures=0
- `rt-sched-utility-20261016-01/baseline.json.gz`: [0].status=emitted
- `rt-sched-utility-20261016-01/baseline.json.gz`: [0].site.status=prepared
- `rt-sched-utility-20261016-01/baseline.json.gz`: [1].status=emitted
- `rt-sched-utility-20261016-01/prepare/4343/component/bindings-0.log.gz`: {"binding_failures":[],"dependency_failures":[],"descriptor_calls":0,"functions":[{"arguments":1,"checked_loop_branches":0,"function":"set_sched_topology","helper_calls":0,"internal_callees":[],"internal_direct_calls":0,"machine_calls":0,"native_direct_calls":0,"unresolved_calls":0}],"source_modified":false}
- `rt-sched-utility-20261016-01/prepare/4343/component/entry-sites.json.gz`: refused[0].status=outside_live_core_text
- `rt-sched-utility-20261016-01/prepare/4343/component/publication-contracts-0.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/rt-scheduler-frontier-20261015-07/tools/publication-current.so", "-passes=ebpfos-btf-publication-arguments,verify", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/utility/units/4343/component/private-library-0.bc", "-o", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/utility/units/4343/component/component-contracts-0.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 3,474 regular files and read 1,715 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-sched-utility-20261016-01/initial-kvm/native/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-sched-utility-20261016-01/initial-kvm/native/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-sched-utility-20261016-01/initial-kvm/native/journal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-sched-utility-20261016-01/kvm/failure/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-sched-utility-20261016-01/kvm/failure/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-sched-utility-20261016-01/kvm/failure/journal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-sched-utility-20261016-01/kvm/compiled/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-sched-utility-20261016-01/kvm/compiled/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

9 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-sched-utility-20261016-01.001.csv](rt-sched-utility-20261016-01.001.csv), [rt-sched-utility-20261016-01.002.csv](rt-sched-utility-20261016-01.002.csv), [rt-sched-utility-20261016-01.003.csv](rt-sched-utility-20261016-01.003.csv), [rt-sched-utility-20261016-01.004.csv](rt-sched-utility-20261016-01.004.csv), [rt-sched-utility-20261016-01.005.csv](rt-sched-utility-20261016-01.005.csv), [rt-sched-utility-20261016-01.006.csv](rt-sched-utility-20261016-01.006.csv), [rt-sched-utility-20261016-01.007.csv](rt-sched-utility-20261016-01.007.csv), [rt-sched-utility-20261016-01.008.csv](rt-sched-utility-20261016-01.008.csv).
