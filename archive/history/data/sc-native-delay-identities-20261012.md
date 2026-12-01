# sc-native-delay-identities-20261012

Recorded 2026-10-10 from `results/sc-native-delay-identities-20261012`. Run date 2026-10-12 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is sc native delay identities 20261012. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-native-delay-identities-20261012/latest-ranking.json.gz`: selected_forward_closures[0].old_verdict.verification=libbpf_failure
- `sc-native-delay-identities-20261012/latest-ranking.json.gz`: selected_forward_closures[0].old_verdict.verifier_message=libbpf: failed to find BTF for extern 'delay_tsc' [11] section: -2
- `sc-native-delay-identities-20261012/latest-ranking.json.gz`: selected_forward_closures[0].old_verdict.function=read_current_timer
- `sc-native-delay-identities-20261012/latest-ranking.json.gz`: selected_forward_closures[0].old_verdict.compiled=true
- `sc-native-delay-identities-20261012/latest-ranking.json.gz`: selected_forward_closures[0].old_verdict.admitted=false
- `sc-native-delay-identities-20261012/original-before.serial.log.gz`: /read_current_timer.o FAIL rc=-2 stage=open executed=false
- `sc-native-delay-identities-20261012/original-before.serial.log.gz`: NATIVE_CONTROL_FAILURES=4
- `sc-native-delay-identities-20261012/original-before.serial.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 3419968 (timeout)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 103 regular files and read 37 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-native-delay-identities-20261012.001.csv](sc-native-delay-identities-20261012.001.csv).
