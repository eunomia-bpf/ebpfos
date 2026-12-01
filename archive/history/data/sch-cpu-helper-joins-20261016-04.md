# sch-cpu-helper-joins-20261016-04

Recorded 2026-10-10 from `results/sch-cpu-helper-joins-20261016-04`. Run date 2026-10-16 (name); workstream SCH. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-151203/compiler-handoffs.md](../../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-151203/compiler-handoffs.md):

> Counts. U and SC retired their full raw trees after analysis/CSV push; their committed extracts retain the source claims. SCH actual runtime evidence remains under results/sch-cpu-helper-joins-20261016-04/. Compressed source extracts,10 actual runtime logs,the before parser,the initial retirement-race stop and this executed reader are under `results/wk-sched-compiler-refresh-20261016T151203Z/sched/compiler-handoff-readback/`. WK adds0 compiler/KVM/link/timing calls. The parser's86 host regression controls are orchestration diagnostics. Images,global contracts,source lifetimes,limits and the historical2048-versus-upstream256 scope remain unchanged.

Recorded command/input/tool observations:

- `sch-cpu-helper-joins-20261016-04/before/4268/native-boundary.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/sch-cpu-helper-joins-20261016-04/types.so -passes=ebpfos-native-set,globaldce,verify /workspaces/repository/.build/sch-cpu-helper-joins-20261016-04/before/4268/image.bc -o /workspaces/repository/.build/sch-cpu-helper-joins-20261016-04/before/4268/unit.bc
- `sch-cpu-helper-joins-20261016-04/after/4268/native-boundary.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/sch-cpu-helper-joins-20261016-04/types.so -passes=ebpfos-native-set,globaldce,verify /workspaces/repository/.build/sch-cpu-helper-joins-20261016-04/after/4268/image.bc -o /workspaces/repository/.build/sch-cpu-helper-joins-20261016-04/after/4268/unit.bc
- `sch-cpu-helper-joins-20261016-04/final/4268/native-boundary.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/sch-cpu-helper-joins-20261016-04/types.so -passes=ebpfos-native-set,globaldce,verify /workspaces/repository/.build/sch-cpu-helper-joins-20261016-04/final/4268/image.bc -o /workspaces/repository/.build/sch-cpu-helper-joins-20261016-04/final/4268/unit.bc

Observed results (source statements, including failed attempts):

- `sch-cpu-helper-joins-20261016-04/packet-controls-initial-failure.log.gz`: test_provider_packet_join.py: error: the following arguments are required: --audit, --btf
- `sch-cpu-helper-joins-20261016-04/selected.json.gz`: [0].failed_subprogram=
- `sch-cpu-helper-joins-20261016-04/source-members.json.gz`: [0].status=retained
- `sch-cpu-helper-joins-20261016-04/source-members.json.gz`: [1].status=retained
- `sch-cpu-helper-joins-20261016-04/source-members.json.gz`: [2].status=retained
- `sch-cpu-helper-joins-20261016-04/kvm-before/compiled/summary.json.gz`: cold_failures=0
- `sch-cpu-helper-joins-20261016-04/kvm-before/compiled/summary.json.gz`: errors=0
- `sch-cpu-helper-joins-20261016-04/kvm-before/compiled/summary.json.gz`: injected_failure=false

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 5,733 regular files and read 2,995 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sch-cpu-helper-joins-20261016-04/kvm-before/failure/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-cpu-helper-joins-20261016-04/kvm-before/failure/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-cpu-helper-joins-20261016-04/kvm-before/failure/journal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-cpu-helper-joins-20261016-04/kvm-before/compiled/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-cpu-helper-joins-20261016-04/kvm-before/compiled/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-cpu-helper-joins-20261016-04/kvm-before/compiled/journal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [sch-cpu-helper-joins-20261016-04.001.csv](sch-cpu-helper-joins-20261016-04.001.csv), [sch-cpu-helper-joins-20261016-04.002.csv](sch-cpu-helper-joins-20261016-04.002.csv), [sch-cpu-helper-joins-20261016-04.003.csv](sch-cpu-helper-joins-20261016-04.003.csv), [sch-cpu-helper-joins-20261016-04.004.csv](sch-cpu-helper-joins-20261016-04.004.csv), [sch-cpu-helper-joins-20261016-04.005.csv](sch-cpu-helper-joins-20261016-04.005.csv), [sch-cpu-helper-joins-20261016-04.006.csv](sch-cpu-helper-joins-20261016-04.006.csv), [sch-cpu-helper-joins-20261016-04.007.csv](sch-cpu-helper-joins-20261016-04.007.csv), [sch-cpu-helper-joins-20261016-04.008.csv](sch-cpu-helper-joins-20261016-04.008.csv), [sch-cpu-helper-joins-20261016-04.009.csv](sch-cpu-helper-joins-20261016-04.009.csv).
