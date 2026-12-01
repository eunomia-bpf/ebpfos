# proto-sched-tail-fault-cost-20261016-01

Recorded 2026-10-10 from `results/proto-sched-tail-fault-cost-20261016-01`. Run date 2026-10-16 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is proto sched tail fault cost 20261016 01. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `proto-sched-tail-fault-cost-20261016-01/attempts/missing-worker-debug/kvm/cost/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `proto-sched-tail-fault-cost-20261016-01/kvm/cost/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `proto-sched-tail-fault-cost-20261016-01/attempts/missing-worker-debug/kvm/cost/control.log.gz`: libbpf: prog 'error_max': failed to relocate calls: -ENOENT
- `proto-sched-tail-fault-cost-20261016-01/kvm/cost/control.log.gz`: libbpf: prog 'bad_bound': BPF program load failed: -EACCES
- `proto-sched-tail-fault-cost-20261016-01/identity.json.gz`: frozen.compiler.loop-counts.so=8595a398276cc8189c875e28e3f52443542d4a7f439c17a6f8547694eccef2f8
- `proto-sched-tail-fault-cost-20261016-01/attempts/missing-worker-debug/identity.json.gz`: frozen.compiler.loop-counts.so=8595a398276cc8189c875e28e3f52443542d4a7f439c17a6f8547694eccef2f8
- `proto-sched-tail-fault-cost-20261016-01/attempts/missing-worker-debug/work/guest-0/cost-guest/serial.log`: RT_COMPONENT_RESULTS_BEGIN
- `proto-sched-tail-fault-cost-20261016-01/kvm/cost/control.log.gz`: libbpf: failed to load object '/cost.o'
- `proto-sched-tail-fault-cost-20261016-01/kvm/cost/control.log.gz`: libbpf: prog 'bad_null': BPF program load failed: -EINVAL
- `proto-sched-tail-fault-cost-20261016-01/kvm/cost/control.log.gz`: libbpf: prog 'bad_null': failed to load: -EINVAL

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 3,225 regular files and read 57 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-sched-tail-fault-cost-20261016-01/attempts/missing-worker-debug/kvm/cost/loads.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-sched-tail-fault-cost-20261016-01/attempts/missing-worker-debug/kvm/cost/checks.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-sched-tail-fault-cost-20261016-01/attempts/missing-worker-debug/kvm/cost/samples.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-sched-tail-fault-cost-20261016-01/kvm/cost/loads.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-sched-tail-fault-cost-20261016-01/kvm/cost/checks.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-sched-tail-fault-cost-20261016-01/kvm/cost/samples.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-sched-tail-fault-cost-20261016-01.001.csv](proto-sched-tail-fault-cost-20261016-01.001.csv).
