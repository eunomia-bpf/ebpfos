# u-sequential-loop-group-20261014

Recorded 2026-10-10 from `results/u-sequential-loop-group-20261014`. Run date 2026-10-14 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is u sequential loop group 20261014. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-sequential-loop-group-20261014/verdicts.json.gz`: [0].before.failure=R7 pointer arithmetic on untrusted_ptr_or_null_ prohibited, null-check it first
- `u-sequential-loop-group-20261014/verdicts.json.gz`: [0].before.checks[1].verdict=rejected
- `u-sequential-loop-group-20261014/fixture-native-serial.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 1105371 (timeout)
- `u-sequential-loop-group-20261014/fixture-before-serial.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 1105558 (timeout)
- `u-sequential-loop-group-20261014/prior-ledger-correction.log.gz`: pcpu_find_block_fit [('before', -13, 'admitted', 'R6 pointer arithmetic on untrusted_ptr_or_null_ prohibited, null-check it first'), ('after', -13, 'admitted', 'R6 pointer arithmetic on untrusted_ptr_or_null_ prohibited, null-check it first')]
- `u-sequential-loop-group-20261014/prior-ledger-correction.log.gz`: propagation_would_overmount [('before', -22, 'rejected', 'infinite loop detected at insn 48'), ('after', 0, 'admitted', '')]
- `u-sequential-loop-group-20261014/prior-ledger-correction.log.gz`: sysfs_streq [('before', -22, 'rejected', 'infinite loop detected at insn 25'), ('after', 0, 'admitted', '')]

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 901 regular files and read 33 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-sequential-loop-group-20261014.001.csv](u-sequential-loop-group-20261014.001.csv).
