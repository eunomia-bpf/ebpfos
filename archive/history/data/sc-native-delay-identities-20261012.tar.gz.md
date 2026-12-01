# sc-native-delay-identities-20261012.tar.gz

Recorded 2026-10-10 from `results/sc-native-delay-identities-20261012.tar.gz`. Run date 2026-10-12 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/NATIVE-DELAY-IDENTITIES-20261012.md](../../archive/experiments/sc-static-calls/NATIVE-DELAY-IDENTITIES-20261012.md):

> # Native delay initializer obligations
>
> Raw: `results/sc-native-delay-identities-20261012/` (compressed, retained).
> Key CSV.
>
> | Rule | Functions newly admitted | Differential test |
> |---|---:|---|
> | Refuse unmaterialized native function initializers at the final type stage; retain compiler-only lists | 0 | Old compiler accepts the broken initializer; 48 corrected host groups pass, four original delay callers refuse before output |
> | Preserve existing native imports | 0 separately credited | Five original CR4 caller bitcodes remain identical; 57 included project dependencies match committed sources |
> | Rank saved static/indirect barriers by frozen CORE and original-image reach | 0 | 49 independent forward/reverse membership checks; current counts in CSV |

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-native-delay-identities-20261012/latest-ranking.json.gz`: selected_forward_closures[0].old_verdict.verification=libbpf_failure
- `sc-native-delay-identities-20261012/latest-ranking.json.gz`: selected_forward_closures[0].old_verdict.verifier_message=libbpf: failed to find BTF for extern 'delay_tsc' [11] section: -2
- `sc-native-delay-identities-20261012/early-source-identities.json.gz`: source_files.tools/componentizer/btf_type_pass.cpp=05d993f08787ff4f4f162211c8d4ebf364cb05f4f1905596af8f2bb201fa5703
- `sc-native-delay-identities-20261012/early-publication-expected.json.gz`: tools/componentizer/btf_type_pass.cpp=05d993f08787ff4f4f162211c8d4ebf364cb05f4f1905596af8f2bb201fa5703
- `sc-native-delay-identities-20261012/latest-ranking.json.gz`: selected_forward_closures[0].old_verdict.function=read_current_timer
- `sc-native-delay-identities-20261012/original-before.serial.log.gz`: NATIVE_CONTROL_FAILURES=4
- `sc-native-delay-identities-20261012/original-before.serial.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 3419968 (timeout)
- `sc-native-delay-identities-20261012/publication-expected.json.gz`: tools/componentizer/btf_type_pass.cpp=0440dbd0dfad0511555c80c2684778ebee616818e225f459626791a324f8218f

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 119 regular files and read 48 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-native-delay-identities-20261012.tar.gz.001.csv](sc-native-delay-identities-20261012.tar.gz.001.csv).
