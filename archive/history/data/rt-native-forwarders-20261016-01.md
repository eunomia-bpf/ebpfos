# rt-native-forwarders-20261016-01

Recorded 2026-10-10 from `results/rt-native-forwarders-20261016-01`. Run date 2026-10-16 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/rt-live/native-forwarder-refusal-analysis.md](../../../experiments/rt-live/native-forwarder-refusal-analysis.md):

> Raw: `results/rt-native-forwarders-20261016-01/`: exact changed triples,
> compiler/include graph, controls, all254-unit logs and three complete KVM arms.
> Two host setup refusals are retained: an orchestration pass-name typo and an
> incorrect initial runner import location. Neither is an admission result.
> Per-source hits, return/state differentials, failed individual differentials
> and per-call costs remain unmeasured; zero timing samples were collected.

Recorded command/input/tool observations:

- `rt-native-forwarders-20261016-01/kvm/failure/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `rt-native-forwarders-20261016-01/kvm/compiled/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `rt-native-forwarders-20261016-01/kvm/native/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `rt-native-forwarders-20261016-01/kvm/failure/controller.log.gz`: libbpf: prog '__wk_load_component': BPF program load failed: -EINVAL
- `rt-native-forwarders-20261016-01/kvm/failure/controller.log.gz`: libbpf: prog '__wk_load_component': failed to load: -EINVAL
- `rt-native-forwarders-20261016-01/unit-44.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/rt-whole-scheduler-20261016-01/native-forwarders/prepare.so", "-passes=ebpfos-native-global-forwarders,verify", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/ondemand/units/4165/component/component-final.bc", "-o", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/native-forwarders/units/44/component-final.bc"], "rc": 0}
- `rt-native-forwarders-20261016-01/unit-224.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/rt-whole-scheduler-20261016-01/native-forwarders/prepare.so", "-passes=ebpfos-native-global-forwarders,verify", "/workspaces/repository/results/rt-descriptor-link-20261016-01/artifacts/bit_wait_timeout/component-final.bc", "-o", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/native-forwarders/units/224/component-final.bc"], "rc": 0}
- `rt-native-forwarders-20261016-01/unit-227.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/rt-whole-scheduler-20261016-01/native-forwarders/prepare.so", "-passes=ebpfos-native-global-forwarders,verify", "/workspaces/repository/results/rt-atomic-branches-20261016-01/artifacts/sched_domains_mutex_lock/component-final.bc", "-o", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/native-forwarders/units/227/component-final.bc"], "rc": 0}
- `rt-native-forwarders-20261016-01/kvm/native/summary.json.gz`: cold_failures=0
- `rt-native-forwarders-20261016-01/kvm/native/summary.json.gz`: errors=0
- `rt-native-forwarders-20261016-01/kvm/native/summary.json.gz`: injected_failure=false

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 2,369 regular files and read 1,320 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-native-forwarders-20261016-01/kvm/failure/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-native-forwarders-20261016-01/kvm/failure/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-native-forwarders-20261016-01/kvm/failure/journal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-native-forwarders-20261016-01/kvm/compiled/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-native-forwarders-20261016-01/kvm/compiled/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-native-forwarders-20261016-01/kvm/compiled/journal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-native-forwarders-20261016-01/kvm/native/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-native-forwarders-20261016-01/kvm/native/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

9 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-native-forwarders-20261016-01.001.csv](rt-native-forwarders-20261016-01.001.csv), [rt-native-forwarders-20261016-01.002.csv](rt-native-forwarders-20261016-01.002.csv), [rt-native-forwarders-20261016-01.003.csv](rt-native-forwarders-20261016-01.003.csv), [rt-native-forwarders-20261016-01.004.csv](rt-native-forwarders-20261016-01.004.csv), [rt-native-forwarders-20261016-01.005.csv](rt-native-forwarders-20261016-01.005.csv), [rt-native-forwarders-20261016-01.006.csv](rt-native-forwarders-20261016-01.006.csv).
