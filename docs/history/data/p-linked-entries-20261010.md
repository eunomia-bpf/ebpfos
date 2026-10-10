# p-linked-entries-20261010

Recorded 2026-10-10 from `results/p-linked-entries-20261010`. Run date 2026-10-10 (name); lane P. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p linked entries 20261010. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `p-linked-entries-20261010/bindings-command-error.log`: clang++-18: error: no such file or directory: '.build/p-linked-branches-20261010/source/tools/componentizer/plan/koperation_binding.cpp'

Observed results (source statements, including failed attempts):

- `p-linked-entries-20261010/scoped.log`: [('__memcpy', True, False, "libbpf: failed to find BTF for extern 'memcpy_orig' [12] section: -2"), ('copy_page_regs', True, False, "arg#0 reference type('UNKNOWN ') size cannot be determined: -22"), ('memcpy', True, False, "libbpf: failed to find BTF for extern 'memcpy_orig' [13] section: -2"), ('memcpy_orig', True, False, "arg#0 reference type('UNKNOWN ') size cannot be determined: -22"), ('memset', True, False, "libbpf: failed to find BTF for extern 'memset_orig' [8] section: -2"), ('memset_orig', True, False, "arg#0 reference type('UNKNOWN ') size cannot be determined: -22"), ('preempt_schedule_notrace_thunk', True, False, "libb
- `p-linked-entries-20261010/bindings-command-error.log`: clang++-18: error: no such file or directory: '.build/p-linked-branches-20261010/source/tools/componentizer/plan/koperation_binding.cpp'
- `p-linked-entries-20261010/scoped.log`: {'id': 0, 'function': '__memcpy', 'compiled': True, 'compiler_stage': 'compiled', 'compiler_message': '', 'admitted': False, 'verification': 'pending', 'instructions': 2, 'load_preparation': 'ready'}
- `p-linked-entries-20261010/scoped.log`: {'id': 7, 'function': 'copy_page_regs', 'compiled': True, 'compiler_stage': 'compiled', 'compiler_message': '', 'admitted': False, 'verification': 'pending', 'instructions': 2497, 'load_preparation': 'ready'}
- `p-linked-entries-20261010/scoped.log`: {'id': 11, 'function': 'memcpy', 'compiled': True, 'compiler_stage': 'compiled', 'compiler_message': '', 'admitted': False, 'verification': 'pending', 'instructions': 2, 'load_preparation': 'ready'}
- `p-linked-entries-20261010/scoped/summary.json`: rows[7].admitted=false
- `p-linked-entries-20261010/scoped/summary.json`: rows[7].failed_subprogram=null
- `p-linked-entries-20261010/scoped/summary.json`: rows[7].own_body_verdict=not_checked

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 145 regular files and read 41 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [p-linked-entries-20261010.001.csv](p-linked-entries-20261010.001.csv).
