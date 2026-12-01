# sch-native-link-20261016-01

Recorded 2026-10-10 from `results/sch-native-link-20261016-01`. Run date 2026-10-16 (name); workstream SCH. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/history/wk-runs/wk-runtime-progress-20261015/sch264-readback.md](../../../docs/history/wk-runs/wk-runtime-progress-20261015/sch264-readback.md):

> Raw `results/sch-native-link-20261016-01/policy-kvm/` and policy-ready.json.gz supply the primary evidence; consumed files and reader are retained compressed under `results/wk-sched-compiler-refresh-20261016T100321Z/sch264-readback/`.0 additional WK compiler/KVM/timing calls. The combined image registers7369 IDs; this differs from WK's currently active4523 verifier image and the separately prepared7370-ID bitfield candidate. No admission delta or cost is transferred between images. No scheduler source file is complete; verifier policy and historical2048 cap stay unchanged.

Recorded command/input/tool observations:

- `sch-native-link-20261016-01/topology/prepared/4328/native-boundary.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/sch-native-link-20261016-01/tools/native-fixed.so -passes=ebpfos-native-set,globaldce,verify /workspaces/repository/.build/sch-native-link-20261016-01/topology/prepared/4328/image.bc -o /workspaces/repository/.build/sch-native-link-20261016-01/topology/prepared/4328/unit.bc
- `sch-native-link-20261016-01/wait_bit/prepared/4194/native-boundary.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/sch-native-link-20261016-01/tools/native-fixed.so -passes=ebpfos-native-set,globaldce,verify /workspaces/repository/.build/sch-native-link-20261016-01/wait_bit/prepared/4194/image.bc -o /workspaces/repository/.build/sch-native-link-20261016-01/wait_bit/prepared/4194/unit.bc
- `sch-native-link-20261016-01/wait_bit/prepared/4190/native-boundary.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/sch-native-link-20261016-01/tools/native-fixed.so -passes=ebpfos-native-set,globaldce,verify /workspaces/repository/.build/sch-native-link-20261016-01/wait_bit/prepared/4190/image.bc -o /workspaces/repository/.build/sch-native-link-20261016-01/wait_bit/prepared/4190/unit.bc

Observed results (source statements, including failed attempts):

- `sch-native-link-20261016-01/native-tool-source.json.gz`: previous_snapshot_failure=quoted LLVM system header was mistaken for a repository header
- `sch-native-link-20261016-01/new-initcall-order.log.gz`: /tmp/p-native-coherent-20261015/source/scripts/generate_initcall_order.pl: ERROR: file /workspaces/repository/.build/sch-native-link-20261016-01//workspaces/repository/.build/sch-native-link-20261016-01/new-initcall.a doesn't exist? at /tmp/p-native-coherent-20261015/source/scripts/generate_initcall_order.pl line 100.
- `sch-native-link-20261016-01/baseline.json.gz`: [0].status=emitted
- `sch-native-link-20261016-01/baseline.json.gz`: [0].site.status=prepared
- `sch-native-link-20261016-01/core-kvm/compiled/summary.json.gz`: cold_failures=0
- `sch-native-link-20261016-01/core-kvm/compiled/summary.json.gz`: errors=0
- `sch-native-link-20261016-01/core-kvm/compiled/summary.json.gz`: injected_failure=false

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 30,858 regular files and read 21,271 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sch-native-link-20261016-01/rest-kvm/failure/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-native-link-20261016-01/rest-kvm/failure/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-native-link-20261016-01/rest-kvm/failure/journal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-native-link-20261016-01/rest-kvm/compiled/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-native-link-20261016-01/rest-kvm/compiled/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-native-link-20261016-01/rest-kvm/compiled/journal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-native-link-20261016-01/policy-kvm/failure/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-native-link-20261016-01/policy-kvm/failure/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

27 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [sch-native-link-20261016-01.001.csv](sch-native-link-20261016-01.001.csv), [sch-native-link-20261016-01.002.csv](sch-native-link-20261016-01.002.csv), [sch-native-link-20261016-01.003.csv](sch-native-link-20261016-01.003.csv), [sch-native-link-20261016-01.004.csv](sch-native-link-20261016-01.004.csv), [sch-native-link-20261016-01.005.csv](sch-native-link-20261016-01.005.csv), [sch-native-link-20261016-01.006.csv](sch-native-link-20261016-01.006.csv), [sch-native-link-20261016-01.007.csv](sch-native-link-20261016-01.007.csv), [sch-native-link-20261016-01.008.csv](sch-native-link-20261016-01.008.csv), [sch-native-link-20261016-01.009.csv](sch-native-link-20261016-01.009.csv), [sch-native-link-20261016-01.010.csv](sch-native-link-20261016-01.010.csv), [sch-native-link-20261016-01.011.csv](sch-native-link-20261016-01.011.csv), [sch-native-link-20261016-01.012.csv](sch-native-link-20261016-01.012.csv), [sch-native-link-20261016-01.013.csv](sch-native-link-20261016-01.013.csv), [sch-native-link-20261016-01.014.csv](sch-native-link-20261016-01.014.csv), [sch-native-link-20261016-01.015.csv](sch-native-link-20261016-01.015.csv), [sch-native-link-20261016-01.016.csv](sch-native-link-20261016-01.016.csv), [sch-native-link-20261016-01.017.csv](sch-native-link-20261016-01.017.csv), [sch-native-link-20261016-01.018.csv](sch-native-link-20261016-01.018.csv), [sch-native-link-20261016-01.019.csv](sch-native-link-20261016-01.019.csv), [sch-native-link-20261016-01.020.csv](sch-native-link-20261016-01.020.csv), [sch-native-link-20261016-01.021.csv](sch-native-link-20261016-01.021.csv), [sch-native-link-20261016-01.022.csv](sch-native-link-20261016-01.022.csv), [sch-native-link-20261016-01.023.csv](sch-native-link-20261016-01.023.csv), [sch-native-link-20261016-01.024.csv](sch-native-link-20261016-01.024.csv), [sch-native-link-20261016-01.025.csv](sch-native-link-20261016-01.025.csv), [sch-native-link-20261016-01.026.csv](sch-native-link-20261016-01.026.csv), [sch-native-link-20261016-01.027.csv](sch-native-link-20261016-01.027.csv), [sch-native-link-20261016-01.028.csv](sch-native-link-20261016-01.028.csv), [sch-native-link-20261016-01.029.csv](sch-native-link-20261016-01.029.csv), [sch-native-link-20261016-01.030.csv](sch-native-link-20261016-01.030.csv), [sch-native-link-20261016-01.031.csv](sch-native-link-20261016-01.031.csv), [sch-native-link-20261016-01.032.csv](sch-native-link-20261016-01.032.csv), [sch-native-link-20261016-01.033.csv](sch-native-link-20261016-01.033.csv), [sch-native-link-20261016-01.034.csv](sch-native-link-20261016-01.034.csv), [sch-native-link-20261016-01.035.csv](sch-native-link-20261016-01.035.csv), [sch-native-link-20261016-01.036.csv](sch-native-link-20261016-01.036.csv), [sch-native-link-20261016-01.037.csv](sch-native-link-20261016-01.037.csv), [sch-native-link-20261016-01.038.csv](sch-native-link-20261016-01.038.csv), [sch-native-link-20261016-01.039.csv](sch-native-link-20261016-01.039.csv), [sch-native-link-20261016-01.040.csv](sch-native-link-20261016-01.040.csv), [sch-native-link-20261016-01.041.csv](sch-native-link-20261016-01.041.csv), [sch-native-link-20261016-01.042.csv](sch-native-link-20261016-01.042.csv), [sch-native-link-20261016-01.043.csv](sch-native-link-20261016-01.043.csv), [sch-native-link-20261016-01.044.csv](sch-native-link-20261016-01.044.csv), [sch-native-link-20261016-01.045.csv](sch-native-link-20261016-01.045.csv), [sch-native-link-20261016-01.046.csv](sch-native-link-20261016-01.046.csv), [sch-native-link-20261016-01.047.csv](sch-native-link-20261016-01.047.csv), [sch-native-link-20261016-01.048.csv](sch-native-link-20261016-01.048.csv), [sch-native-link-20261016-01.049.csv](sch-native-link-20261016-01.049.csv).
