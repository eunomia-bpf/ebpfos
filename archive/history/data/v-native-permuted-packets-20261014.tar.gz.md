# v-native-permuted-packets-20261014.tar.gz

Recorded 2026-10-10 from `results/v-native-permuted-packets-20261014.tar.gz`. Run date 2026-10-14 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/NATIVE-PERMUTED-PACKETS-20261014.md](../../../experiments/v-verifier/NATIVE-PERMUTED-PACKETS-20261014.md):

> CSV cites raw `results/v-native-permuted-packets-20261014/`: final receipts `baseline/kvm/2.tar.gz` and `candidate/kvm/2.tar.gz`, compiler/export/control evidence `checks.tar.gz`, and paired `differential/execution-final-{native,bpf}-execution.txt.gz`. This checks every WK112157 compilation loss. Both compiler arms share frozen source/supporting stages; the packet binding differs. Corresponding native C exports use checker `215e4ffe8`, four CPUs/4 GiB and unchanged budgets. No whole-image preparation or batch was run.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-native-permuted-packets-20261014/publication/reproduced-whitespace.log.gz`: +root,shmem_get_unmapped_area,baseline,True,not_checked,-2,open,,,libbpf: failed to find BTF for extern 'do_no_restart_syscall': -2,results/v-native-permuted-packets-20261014/baseline/kvm/2.tar.gz
- `v-native-permuted-packets-20261014/publication/reproduced-whitespace.log.gz`: +root,check_brk_limits,baseline,True,not_checked,-2,open,,,libbpf: failed to find BTF for extern 'do_no_restart_syscall': -2,results/v-native-permuted-packets-20261014/baseline/kvm/2.tar.gz
- `v-native-permuted-packets-20261014/retirement.json.gz`: retired[0].reason=superseded owned derived image; compressed compiler/KVM diagnostics retained
- `v-native-permuted-packets-20261014/retirement.json.gz`: retired[1].reason=fully refused native input; compressed earlier output remains in checks.tar.gz
- `v-native-permuted-packets-20261014/retirement.json.gz`: retired[2].reason=fully refused native input; compressed earlier output remains in checks.tar.gz
- `v-native-permuted-packets-20261014/image-build/linux-final-link.log.gz`: removed VAR 24584 TRACE_SYSTEM____GFP_NOFAIL_BIT .init.data offset=549528 size=8 source_size=8 matches=0
- `v-native-permuted-packets-20261014/image-build/linux-final-link.log.gz`: kept 60734 types; removed 583 invalid allocation descriptions
- `v-native-permuted-packets-20261014/image-build/linux-zoffset-symbols.log.gz`: 00000000002da890 t error

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 161 regular files and read 108 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-native-permuted-packets-20261014.tar.gz.001.csv](v-native-permuted-packets-20261014.tar.gz.001.csv), [v-native-permuted-packets-20261014.tar.gz.002.csv](v-native-permuted-packets-20261014.tar.gz.002.csv), [v-native-permuted-packets-20261014.tar.gz.003.csv](v-native-permuted-packets-20261014.tar.gz.003.csv), [v-native-permuted-packets-20261014.tar.gz.004.csv](v-native-permuted-packets-20261014.tar.gz.004.csv), [v-native-permuted-packets-20261014.tar.gz.005.csv](v-native-permuted-packets-20261014.tar.gz.005.csv), [v-native-permuted-packets-20261014.tar.gz.006.csv](v-native-permuted-packets-20261014.tar.gz.006.csv), [v-native-permuted-packets-20261014.tar.gz.007.csv](v-native-permuted-packets-20261014.tar.gz.007.csv), [v-native-permuted-packets-20261014.tar.gz.008.csv](v-native-permuted-packets-20261014.tar.gz.008.csv).
