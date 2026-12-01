# rt-provider-closure-20261016-01

Recorded 2026-10-10 from `results/rt-provider-closure-20261016-01`. Run date 2026-10-16 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/rt-live/provider-analysis.md](../../../experiments/rt-live/provider-analysis.md):

> Raw: `results/rt-provider-closure-20261016-01/`; extract with
> `python3 experiments/rt-live/provider_review.py --run RAW --out EXTRACTS
> --native EXECUTION_VMLINUX`. This is a four-root closure repair derived from
> previous actual `missing_compiled_body` refusals. It uses the retained BusyBox
> 025403 admitted-source archive and execution-compatible182-entry artifact
> pool. There is no whole-image batch, native image rebuild, new KOperation,
> verifier change or budget increase. The image retains its historical2,048
> subprogram cap; these runs do not establish upstream256-budget admission.

Recorded command/input/tool observations:

- `rt-provider-closure-20261016-01/failure/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `rt-provider-closure-20261016-01/compiled/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `rt-provider-closure-20261016-01/dependent-kvm/failure/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `rt-provider-closure-20261016-01/failure/summary.json.gz`: load_failures=0
- `rt-provider-closure-20261016-01/failure/summary.json.gz`: cold_failures=0
- `rt-provider-closure-20261016-01/baseline.json.gz`: [0].status=emitted
- `rt-provider-closure-20261016-01/baseline.json.gz`: [0].site.status=prepared
- `rt-provider-closure-20261016-01/baseline.json.gz`: [1].status=emitted
- `rt-provider-closure-20261016-01/prepare/4675/component/bindings-0.log.gz`: {"binding_failures":[],"dependency_failures":[],"descriptor_calls":9,"functions":[{"arguments":3,"checked_loop_branches":0,"function":"account_system_time","helper_calls":0,"internal_callees":["account_guest_time"],"internal_direct_calls":1,"machine_calls":5,"native_direct_calls":0,"unresolved_calls":0},{"arguments":2,"checked_loop_branches":0,"function":"account_guest_time","helper_calls":1,"internal_callees":[],"internal_direct_calls":0,"machine_calls":4,"native_direct_calls":0,"unresolved_calls":0}],"source_modified":false}
- `rt-provider-closure-20261016-01/prepare/4675/component/entry-sites.json.gz`: entries[0].status=prepared
- `rt-provider-closure-20261016-01/prepare/4675/component/publication-contracts-0.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/rt-scheduler-frontier-20261015-07/tools/publication-current.so", "-passes=ebpfos-btf-publication-arguments,verify", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/providers/units/4675/component/private-library-0.bc", "-o", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/providers/units/4675/component/component-contracts-0.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4,851 regular files and read 1,822 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-provider-closure-20261016-01/failure/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-provider-closure-20261016-01/failure/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-provider-closure-20261016-01/failure/journal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-provider-closure-20261016-01/compiled/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-provider-closure-20261016-01/compiled/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-provider-closure-20261016-01/compiled/journal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-provider-closure-20261016-01/dependent-kvm/failure/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-provider-closure-20261016-01/dependent-kvm/failure/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

15 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-provider-closure-20261016-01.001.csv](rt-provider-closure-20261016-01.001.csv), [rt-provider-closure-20261016-01.002.csv](rt-provider-closure-20261016-01.002.csv), [rt-provider-closure-20261016-01.003.csv](rt-provider-closure-20261016-01.003.csv), [rt-provider-closure-20261016-01.004.csv](rt-provider-closure-20261016-01.004.csv), [rt-provider-closure-20261016-01.005.csv](rt-provider-closure-20261016-01.005.csv), [rt-provider-closure-20261016-01.006.csv](rt-provider-closure-20261016-01.006.csv), [rt-provider-closure-20261016-01.007.csv](rt-provider-closure-20261016-01.007.csv), [rt-provider-closure-20261016-01.008.csv](rt-provider-closure-20261016-01.008.csv), [rt-provider-closure-20261016-01.009.csv](rt-provider-closure-20261016-01.009.csv).
