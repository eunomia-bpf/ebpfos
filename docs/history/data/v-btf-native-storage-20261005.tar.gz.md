# v-btf-native-storage-20261005.tar.gz

Recorded 2026-10-10 from `results/v-btf-native-storage-20261005.tar.gz`. Run date 2026-10-05 (name); lane V; stored allocation 372,195,328 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Raw evidence: `results/v-btf-native-storage-20261005.tar.gz`, with actual
> objects, frozen C++ sources/plugins, stock/composed KVM transcripts, type and
> byte comparisons, and raw compiler reasons. The cited
> `cited-ir/ktime-control.bc` and `ktime-candidate.bc` retain the actual captured
> IR diagnosis and its candidate. Full cohort IR and images stay outside
> results. Completed logs are compressed; owned build output and expanded raw
> results are removed only after all archived file hashes and gzip integrity
> are checked.

Recorded command/input/tool observations:

- `v-btf-native-storage-20261005/composed/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Mon Oct  5 15:32:17 UTC 2026
- `v-btf-native-storage-20261005/composed/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Mon Oct  5 15:32:17 UTC 2026
- `v-btf-native-storage-20261005/full/10788-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/v-btf-native-storage/modules/functions/10788/10.bc -o /workspaces/repository/.build/v-btf-native-storage/modules/objects/10788.o

Observed results (source statements, including failed attempts):

- `v-btf-native-storage-20261005/c775-matching-comparison.json`: raw_compiler_reason_changed[0].before=error: kernel-src/arch/x86/mm/fault.c:757:2: in function __bad_area_nosemaphore void (ptr): 0x57550c2d7f60: i64 = GlobalAddress<ptr @_printk> 0, kernel-src/arch/x86/mm/fault.c:757:2 @[ kernel-src/arch/x86/mm/fault.c:816:3 ] too many arguments
- `v-btf-native-storage-20261005/c775-matching-comparison.json`: raw_compiler_reason_changed[0].after=error: kernel-src/arch/x86/mm/fault.c:757:2: in function __bad_area_nosemaphore void (ptr): 0x5f5f037c4b00: i64 = GlobalAddress<ptr @_printk> 0, kernel-src/arch/x86/mm/fault.c:757:2 @[ kernel-src/arch/x86/mm/fault.c:816:3 ] too many arguments
- `v-btf-native-storage-20261005/c775-matching-comparison.json`: counts.c=610
- `v-btf-native-storage-20261005/c775-matching-comparison.json`: counts.accepted=20
- `v-btf-native-storage-20261005/c775-matching-comparison.json`: counts.b=46
- `v-btf-native-storage-20261005/type-report-comparison.json`: original-full.totals.call_parameters.after=636
- `v-btf-native-storage-20261005/type-report-comparison.json`: original-full.totals.import_prototypes.before=42870
- `v-btf-native-storage-20261005/type-report-comparison.json`: original-full.totals.import_prototypes.after=42870

The extract contains 338,916 observation/field/table rows from 3655 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 63,252 regular files and read 32,616 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- v-btf-native-storage-20261005/full/koperation-data/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-btf-native-storage-20261005/full/koperation-data/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-btf-native-storage-20261005/full-resume/koperation-data/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-btf-native-storage-20261005/full-resume/koperation-data/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-btf-native-storage-20261005/original-full/koperation-data/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-btf-native-storage-20261005/original-full/koperation-data/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-btf-native-storage-20261005/original-full-resume/koperation-data/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-btf-native-storage-20261005/original-full-resume/koperation-data/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review

14 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [v-btf-native-storage-20261005.tar.gz.001.csv](v-btf-native-storage-20261005.tar.gz.001.csv), [v-btf-native-storage-20261005.tar.gz.002.csv](v-btf-native-storage-20261005.tar.gz.002.csv), [v-btf-native-storage-20261005.tar.gz.003.csv](v-btf-native-storage-20261005.tar.gz.003.csv), [v-btf-native-storage-20261005.tar.gz.004.csv](v-btf-native-storage-20261005.tar.gz.004.csv), [v-btf-native-storage-20261005.tar.gz.005.csv](v-btf-native-storage-20261005.tar.gz.005.csv), [v-btf-native-storage-20261005.tar.gz.006.csv](v-btf-native-storage-20261005.tar.gz.006.csv), [v-btf-native-storage-20261005.tar.gz.007.csv](v-btf-native-storage-20261005.tar.gz.007.csv), [v-btf-native-storage-20261005.tar.gz.008.csv](v-btf-native-storage-20261005.tar.gz.008.csv), [v-btf-native-storage-20261005.tar.gz.009.csv](v-btf-native-storage-20261005.tar.gz.009.csv), [v-btf-native-storage-20261005.tar.gz.010.csv](v-btf-native-storage-20261005.tar.gz.010.csv), [v-btf-native-storage-20261005.tar.gz.011.csv](v-btf-native-storage-20261005.tar.gz.011.csv), [v-btf-native-storage-20261005.tar.gz.012.csv](v-btf-native-storage-20261005.tar.gz.012.csv), [v-btf-native-storage-20261005.tar.gz.013.csv](v-btf-native-storage-20261005.tar.gz.013.csv), [v-btf-native-storage-20261005.tar.gz.014.csv](v-btf-native-storage-20261005.tar.gz.014.csv), [v-btf-native-storage-20261005.tar.gz.015.csv](v-btf-native-storage-20261005.tar.gz.015.csv), [v-btf-native-storage-20261005.tar.gz.016.csv](v-btf-native-storage-20261005.tar.gz.016.csv), [v-btf-native-storage-20261005.tar.gz.017.csv](v-btf-native-storage-20261005.tar.gz.017.csv), [v-btf-native-storage-20261005.tar.gz.018.csv](v-btf-native-storage-20261005.tar.gz.018.csv), [v-btf-native-storage-20261005.tar.gz.019.csv](v-btf-native-storage-20261005.tar.gz.019.csv), [v-btf-native-storage-20261005.tar.gz.020.csv](v-btf-native-storage-20261005.tar.gz.020.csv), [v-btf-native-storage-20261005.tar.gz.021.csv](v-btf-native-storage-20261005.tar.gz.021.csv), [v-btf-native-storage-20261005.tar.gz.022.csv](v-btf-native-storage-20261005.tar.gz.022.csv), [v-btf-native-storage-20261005.tar.gz.023.csv](v-btf-native-storage-20261005.tar.gz.023.csv), [v-btf-native-storage-20261005.tar.gz.024.csv](v-btf-native-storage-20261005.tar.gz.024.csv), [v-btf-native-storage-20261005.tar.gz.025.csv](v-btf-native-storage-20261005.tar.gz.025.csv), [v-btf-native-storage-20261005.tar.gz.026.csv](v-btf-native-storage-20261005.tar.gz.026.csv), [v-btf-native-storage-20261005.tar.gz.027.csv](v-btf-native-storage-20261005.tar.gz.027.csv), [v-btf-native-storage-20261005.tar.gz.028.csv](v-btf-native-storage-20261005.tar.gz.028.csv), [v-btf-native-storage-20261005.tar.gz.029.csv](v-btf-native-storage-20261005.tar.gz.029.csv), [v-btf-native-storage-20261005.tar.gz.030.csv](v-btf-native-storage-20261005.tar.gz.030.csv), [v-btf-native-storage-20261005.tar.gz.031.csv](v-btf-native-storage-20261005.tar.gz.031.csv), [v-btf-native-storage-20261005.tar.gz.032.csv](v-btf-native-storage-20261005.tar.gz.032.csv), [v-btf-native-storage-20261005.tar.gz.033.csv](v-btf-native-storage-20261005.tar.gz.033.csv), [v-btf-native-storage-20261005.tar.gz.034.csv](v-btf-native-storage-20261005.tar.gz.034.csv), [v-btf-native-storage-20261005.tar.gz.035.csv](v-btf-native-storage-20261005.tar.gz.035.csv), [v-btf-native-storage-20261005.tar.gz.036.csv](v-btf-native-storage-20261005.tar.gz.036.csv), [v-btf-native-storage-20261005.tar.gz.037.csv](v-btf-native-storage-20261005.tar.gz.037.csv), [v-btf-native-storage-20261005.tar.gz.038.csv](v-btf-native-storage-20261005.tar.gz.038.csv), [v-btf-native-storage-20261005.tar.gz.039.csv](v-btf-native-storage-20261005.tar.gz.039.csv), [v-btf-native-storage-20261005.tar.gz.040.csv](v-btf-native-storage-20261005.tar.gz.040.csv), [v-btf-native-storage-20261005.tar.gz.041.csv](v-btf-native-storage-20261005.tar.gz.041.csv), [v-btf-native-storage-20261005.tar.gz.042.csv](v-btf-native-storage-20261005.tar.gz.042.csv), [v-btf-native-storage-20261005.tar.gz.043.csv](v-btf-native-storage-20261005.tar.gz.043.csv), [v-btf-native-storage-20261005.tar.gz.044.csv](v-btf-native-storage-20261005.tar.gz.044.csv), [v-btf-native-storage-20261005.tar.gz.045.csv](v-btf-native-storage-20261005.tar.gz.045.csv), [v-btf-native-storage-20261005.tar.gz.046.csv](v-btf-native-storage-20261005.tar.gz.046.csv), [v-btf-native-storage-20261005.tar.gz.047.csv](v-btf-native-storage-20261005.tar.gz.047.csv), [v-btf-native-storage-20261005.tar.gz.048.csv](v-btf-native-storage-20261005.tar.gz.048.csv), [v-btf-native-storage-20261005.tar.gz.049.csv](v-btf-native-storage-20261005.tar.gz.049.csv).
