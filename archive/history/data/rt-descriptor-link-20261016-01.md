# rt-descriptor-link-20261016-01

Recorded 2026-10-10 from `results/rt-descriptor-link-20261016-01`. Run date 2026-10-16 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/rt-live/descriptor-analysis.md](../../../experiments/rt-live/descriptor-analysis.md):

> Raw: `results/rt-descriptor-link-20261016-01/`. Three owned four-vCPU/2GB KVM
> boots run native Linux separately, normal activation and forced workload
> failure. Both compiled arms independently load and bind230, preserve all224
> residents, publish the six new ready entries in one arrival journal, update
> versions and restore all230. One additional candidate refuses load in both
> copies; no cold-link or controller errors occur. All3,644 entry-byte checks
> pass, including direct-JMP targets, invalid-prefix preservation and reverse
> restoration. Arms, journals,
> entry bytes.

Recorded command/input/tool observations:

- `rt-descriptor-link-20261016-01/kvm/failure/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `rt-descriptor-link-20261016-01/kvm/compiled/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `rt-descriptor-link-20261016-01/kvm/native/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `rt-descriptor-link-20261016-01/host-controls-final.log.gz`: {"binding_failures":[],"dependency_failures":[],"descriptor_calls":0,"functions":[{"arguments":0,"checked_loop_branches":1,"function":"candidate","helper_calls":0,"internal_callees":[],"internal_direct_calls":0,"machine_calls":1,"native_direct_calls":0,"unresolved_calls":0}],"source_modified":false}
- `rt-descriptor-link-20261016-01/host-controls-final.log.gz`: {"binding_failures":[{"compiled_id":0,"function":"candidate","image_id":0,"symbol":""}],"dependency_failures":[],"descriptor_calls":1,"functions":[{"arguments":0,"checked_loop_branches":0,"function":"candidate","helper_calls":0,"internal_callees":[],"internal_direct_calls":0,"machine_calls":1,"native_direct_calls":0,"unresolved_calls":0}],"source_modified":false}
- `rt-descriptor-link-20261016-01/before.json.gz`: [0].reason=image-link: instruction disagrees with source binding
- `rt-descriptor-link-20261016-01/before.json.gz`: [1].reason=image-link: instruction disagrees with source binding
- `rt-descriptor-link-20261016-01/before.json.gz`: [2].reason=image-link: instruction disagrees with source binding
- `rt-descriptor-link-20261016-01/prepare/4326/component/bindings-0.log.gz`: {"binding_failures":[],"dependency_failures":[],"descriptor_calls":1,"functions":[{"arguments":0,"checked_loop_branches":0,"function":"sched_domains_mutex_lock","helper_calls":0,"internal_callees":["__ebpfos_native_member___mutex_lock_slowpath"],"internal_direct_calls":1,"machine_calls":1,"native_direct_calls":0,"unresolved_calls":0},{"arguments":1,"checked_loop_branches":0,"function":"__ebpfos_native_member___mutex_lock_slowpath","helper_calls":0,"internal_callees":[],"internal_direct_calls":0,"machine_calls":0,"native_direct_calls":1,"unresolved_calls":0}],"source_modified":false}
- `rt-descriptor-link-20261016-01/prepare/4326/component/entry-sites.json.gz`: entries[0].status=prepared
- `rt-descriptor-link-20261016-01/prepare/4326/component/publication-contracts-0.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/rt-scheduler-frontier-20261015-07/tools/publication-current.so", "-passes=ebpfos-btf-publication-arguments,verify", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/descriptor/units/4326/component/private-library-0.bc", "-o", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/descriptor/units/4326/component/component-contracts-0.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 3,306 regular files and read 1,348 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-descriptor-link-20261016-01/host-controls-final.csv: no unambiguous named header; cells retained by position, column meanings need review
- rt-descriptor-link-20261016-01/diagnostic.json.gz: JSON parsing failed; preserved diagnostic lines only
- rt-descriptor-link-20261016-01/build-diagnostic.json.gz: JSON parsing failed; preserved diagnostic lines only
- rt-descriptor-link-20261016-01/host-controls.csv: no unambiguous named header; cells retained by position, column meanings need review
- rt-descriptor-link-20261016-01/kvm/failure/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-descriptor-link-20261016-01/kvm/failure/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-descriptor-link-20261016-01/kvm/failure/journal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-descriptor-link-20261016-01/kvm/compiled/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

13 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-descriptor-link-20261016-01.001.csv](rt-descriptor-link-20261016-01.001.csv), [rt-descriptor-link-20261016-01.002.csv](rt-descriptor-link-20261016-01.002.csv), [rt-descriptor-link-20261016-01.003.csv](rt-descriptor-link-20261016-01.003.csv), [rt-descriptor-link-20261016-01.004.csv](rt-descriptor-link-20261016-01.004.csv), [rt-descriptor-link-20261016-01.005.csv](rt-descriptor-link-20261016-01.005.csv), [rt-descriptor-link-20261016-01.006.csv](rt-descriptor-link-20261016-01.006.csv).
