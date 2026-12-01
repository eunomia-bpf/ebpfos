# v-contract-regressions-20261014

Recorded 2026-10-10 from `results/v-contract-regressions-20261014`. Run date 2026-10-14 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/OUTLINED-BYTE-WRITERS-20261014.md](../../../experiments/v-verifier/OUTLINED-BYTE-WRITERS-20261014.md):

> Raw receipts, source/compiler snapshots, failed candidates, commands and guest outputs are compressed under `results/v-contract-regressions-20261014/`; key CSV. WK's `184705Z` worklist selects 561 V bodies; its largest scalar-access group is 124. These two regression repairs are outside that BusyBox share. `acpi_ut_check_and_repair_ascii` still has the unconstrained diagnostic-count stop (`value_size=12 off=8 size=-1`). VMA's rotate leaf admits, but real callbacks 151/152 still stop at scalar pointer reloads at instruction 12, before calling rotate.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-contract-regressions-20261014/differential/bpf-kvm.log.gz`: libbpf: prog '__v_scalar_driver': BPF program load failed: -EACCES
- `v-contract-regressions-20261014/differential/bpf-kvm.log.gz`: libbpf: prog '__v_scalar_driver': failed to load: -EACCES
- `v-contract-regressions-20261014/csv-whitespace-failure.log.gz`: +UUID caller regressions,uuid_parse,candidate_stop,"10: (bf) r1 = r3                      ; R1=mem_or_null(id=1,sz=16) R3=mem_or_null(id=1,sz=16); 11: (85) call pc+1; arg#0 is expected to be non-NULL; Caller passes invalid args into func#2 ('__wk_btf_5f5f656270666f735f636f6e7374616e745f617267735f5f5f757569645f70617273655f325f31'); processed 10 insns (limit 1000000) max_states_per_insn 0 total_states 1 peak_states 1 mark_read 0",results/v-contract-regressions-20261014/records.json.gz
- `v-contract-regressions-20261014/csv-whitespace-failure.log.gz`: +UUID caller regressions,uuid_parse,baseline_stop,"10: (bf) r1 = r3                      ; R1=mem_or_null(id=1,sz=16) R3=mem_or_null(id=1,sz=16); 11: (85) call pc+1; arg#0 is expected to be non-NULL; Caller passes invalid args into func#2 ('__wk_btf_5f5f656270666f735f636f6e7374616e745f617267735f5f5f757569645f70617273655f325f31'); processed 10 insns (limit 1000000) max_states_per_insn 0 total_states 1 peak_states 1 mark_read 0",results/v-contract-regressions-20261014/records.json.gz
- `v-contract-regressions-20261014/csv-whitespace-failure.log.gz`: +UUID caller regressions,guid_parse,candidate_stop,"10: (bf) r1 = r3                      ; R1=mem_or_null(id=1,sz=16) R3=mem_or_null(id=1,sz=16); 11: (85) call pc+1; arg#0 is expected to be non-NULL; Caller passes invalid args into func#2 ('__wk_btf_5f5f656270666f735f636f6e7374616e745f617267735f5f5f757569645f70617273655f325f30'); processed 10 insns (limit 1000000) max_states_per_insn 0 total_states 1 peak_states 1 mark_read 0",results/v-contract-regressions-20261014/records.json.gz
- `v-contract-regressions-20261014/differential/bpf-kvm.log.gz`: libbpf: failed to load object '/program.o'
- `v-contract-regressions-20261014/differential/bpf-kvm.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 1093138 (timeout)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 49 regular files and read 31 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-contract-regressions-20261014.001.csv](v-contract-regressions-20261014.001.csv).
