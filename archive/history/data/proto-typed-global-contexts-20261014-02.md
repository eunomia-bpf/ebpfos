# proto-typed-global-contexts-20261014-02

Recorded 2026-10-10 from `results/proto-typed-global-contexts-20261014-02`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/typed-memory/typed-global-call-contexts/analysis.md](../../../experiments/proto/archive/typed-memory/typed-global-call-contexts/analysis.md):

> The focused KVM run in `results/proto-typed-global-contexts-20261014-02/`
> admits all three typed callers and independently verifies all three unchanged
> Linux definitions. The byte-map arms reject before their definitions are
> checked. Processed instruction counts are **48 / 7,972 / 72** for
> `ptrace_may_access`, `cputime_adjust` and `swake_up_one`; each log retains the
> unchanged **1,000,000** instruction limit. This adds no original-root admission
> to U's previously admitted storage group; it adds actual execution evidence.

Recorded command/input/tool observations:

- `proto-typed-global-contexts-20261014-02/compiled/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `proto-typed-global-contexts-20261014-02/native/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `proto-typed-global-contexts-20261014-02/compiled/cputime_adjust-map.log.gz`: libbpf: prog '__wk_load_test': BPF program load failed: -EACCES
- `proto-typed-global-contexts-20261014-02/compiled/cputime_adjust-map.log.gz`: libbpf: prog '__wk_load_test': failed to load: -EACCES
- `proto-typed-global-contexts-20261014-02/native-serial.log.gz`: PROTO_RESULTS_BEGIN
- `proto-typed-global-contexts-20261014-02/native-serial.log.gz`: PROTO_RESULTS_END
- `proto-typed-global-contexts-20261014-02/compiled-serial.log.gz`: PROTO_RESULTS_BEGIN
- `proto-typed-global-contexts-20261014-02/native/kernel.log.gz`: [    2.627226] RESULT,swake_up_one,255,1,1,0,0,0,0,0,0,0
- `proto-typed-global-contexts-20261014-02/native/kernel.log.gz`: [    2.629646] busybox (78) used greatest stack depth: 13800 bytes left
- `proto-typed-global-contexts-20261014-02/native/kernel.log.gz`: [    2.634735] busybox (79) used greatest stack depth: 13688 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 96 regular files and read 50 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-typed-global-contexts-20261014-02/compiled/ptrace_may_access-typed.csv.gz: some rows disagree with the table header; the CSV records the extent
- proto-typed-global-contexts-20261014-02/compiled/ptrace_may_access-typed.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-typed-global-contexts-20261014-02/compiled/cputime_adjust-typed.csv.gz: some rows disagree with the table header; the CSV records the extent
- proto-typed-global-contexts-20261014-02/compiled/cputime_adjust-typed.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-typed-global-contexts-20261014-02/compiled/swake_up_one-typed.csv.gz: some rows disagree with the table header; the CSV records the extent
- proto-typed-global-contexts-20261014-02/compiled/swake_up_one-typed.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-typed-global-contexts-20261014-02/compiled/ptrace_may_access-map.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-typed-global-contexts-20261014-02/compiled/cputime_adjust-map.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

9 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [proto-typed-global-contexts-20261014-02.001.csv](proto-typed-global-contexts-20261014-02.001.csv).
