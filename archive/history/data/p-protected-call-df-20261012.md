# p-protected-call-df-20261012

Recorded 2026-10-10 from `results/p-protected-call-df-20261012`. Run date 2026-10-12 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p protected call df 20261012. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-protected-call-df-20261012/candidate-controls.log`: AssertionError: ('intact', {'admission_measured': False, 'assembly_aliases': 0, 'auxiliary_definitions': [], 'caller_variants': 0, 'definitions': ['protected_call_leaf0', 'protected_call_leaf1'], 'existing_ir_bodies': 0, 'failure_clusters': {}, 'functions': [{'abi_failure': '', 'closures_blocked': 0, 'decode_failure': '', 'decoded_instructions': 5, 'direction_flag_clear_on_entry': True, 'failure': '', 'function': 'protected_call_leaf0', 'lifted': True, 'object': '/workspaces/repository/results/p-protected-call-df-20261012/candidate/calls.o', 'opcodes': {'ADD64ri8': 1, 'LEA64r': 2, 'MOV64rr': 1, 'RET64': 1}, 'rebound_protected_call_s
- `p-protected-call-df-20261012/original-check.log`: 1 copy_siginfo_to_user {'file_rc': 0, 'message': 'error: unlowered x86 assembly: opcode=CALL64pcrel32; exception recovery required at offset 0: type/data 3, fixup section .text offset 5 in copy_siginfo_to_user at line 5454892', 'rebound_calls': 1, 'unresolved': 0, 'stage': 'assembly-requirements', 'compiled': False, 'instructions': None} {'file_rc': 0, 'message': 'error: unlowered x86 assembly: opcode=CALL64pcrel32; exception recovery required at offset 0: type/data 3, fixup section .text offset 5 in copy_siginfo_to_user at line 5454892', 'rebound_calls': 1, 'unresolved': 0, 'stage': 'assembly-requirements', 'compiled': False, 'inst
- `p-protected-call-df-20261012/original-context.json`: plugins.loop-counts=39de9b6677851c44c48976ceee2b9e0987677c43ad0bb04cea29eef96cb4d5be
- `p-protected-call-df-20261012/baseline-linked/intact.report.json`: functions[1].decode_failure=
- `p-protected-call-df-20261012/baseline-linked/intact.report.json`: functions[1].failure=
- `p-protected-call-df-20261012/baseline-linked/intact.report.json`: functions[1].status=lifted

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 830 regular files and read 165 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- p-protected-call-df-20261012/candidate-linked/features.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-protected-call-df-20261012/baseline/features.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-protected-call-df-20261012/candidate/features.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-protected-call-df-20261012/baseline-serial/features.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-protected-call-df-20261012/baseline-linked/features.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [p-protected-call-df-20261012.001.csv](p-protected-call-df-20261012.001.csv).
