# p-linked-entries-20261010.tar.gz

Recorded 2026-10-10 from `results/p-linked-entries-20261010.tar.gz`. Run date 2026-10-10 (name); lane P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/BATCH.md](../../../experiments/p-asm-files/BATCH.md):

> Linked-entry CSV cites
> `results/p-linked-entries-20261010.tar.gz`
> (expanded run `results/p-linked-entries-20261010/`): LLVM 18.1.3, frozen compiler,
> canonical IR/features/25-descriptor BTF and original ELF streamed in memory.
> The eight bodies are `__memcpy`, `memcpy`, `memcpy_orig`, `memset`, `memset_orig`,
> `copy_page_regs` and the two `preempt_schedule*_thunk` bodies. Scoped WK `073245`
> stages compile all eight; three loads stop at pointer prototypes (V), five at
> unlinked real callees. None reaches its own-body verdict. External conditional and indirect
> transfers, interior entries, data, oversized extents and ambiguous map aliases
> remain refused. `__switch_to_asm` now reaches its unbound incoming-register
> requirement (P7); no execution context is invented. Family execution uses
> canonical native Linux / retained `070ca0e24` L1 BPF separately. No P-owned loss
> in completed WK and no separate whole-image compilation/load; WK's next full
> run supplies admission/closure attribution.

Recorded command/input/tool observations:

- `p-linked-entries-20261010/build-commands.md`: LLVM 18.1.3 / clang++-18; actual compile commands in build.sh. compiler-base.txt records the source base; compiler-snapshot.tar.gz contains the frozen tree, baseline header/CLI, candidate CLI and three coherent MC plugins, plus the WK 073245 generated stages used by scoped.py. No canonical IR, BTF or images in the snapshot. Diagnostic check.cpp/check use the baseline header's symbol-only resolver; diagnose.py streams the original ELF from its existing archive. All-120 old/new arguments and stdin member: all120-commands.json, run-all.py. Outputs ba
- `p-linked-entries-20261010/bindings-command-error.log`: clang++-18: error: no such file or directory: '.build/p-linked-branches-20261010/source/tools/componentizer/plan/koperation_binding.cpp'

Observed results (source statements, including failed attempts):

- `p-linked-entries-20261010/invalid-family.log`: run-family.py: error: --linked-entry-tails requires configured-cfg
- `p-linked-entries-20261010/scoped.log`: [('__memcpy', True, False, "libbpf: failed to find BTF for extern 'memcpy_orig' [12] section: -2"), ('copy_page_regs', True, False, "arg#0 reference type('UNKNOWN ') size cannot be determined: -22"), ('memcpy', True, False, "libbpf: failed to find BTF for extern 'memcpy_orig' [13] section: -2"), ('memcpy_orig', True, False, "arg#0 reference type('UNKNOWN ') size cannot be determined: -22"), ('memset', True, False, "libbpf: failed to find BTF for extern 'memset_orig' [8] section: -2"), ('memset_orig', True, False, "arg#0 reference type('UNKNOWN ') size cannot be determined: -22"), ('preempt_schedule_notrace_thunk', True, False, "libb
- `p-linked-entries-20261010/scoped.log`: {'id': 0, 'function': '__memcpy', 'compiled': True, 'compiler_stage': 'compiled', 'compiler_message': '', 'admitted': False, 'verification': 'pending', 'instructions': 2, 'load_preparation': 'ready'}
- `p-linked-entries-20261010/scoped.log`: {'id': 7, 'function': 'copy_page_regs', 'compiled': True, 'compiler_stage': 'compiled', 'compiler_message': '', 'admitted': False, 'verification': 'pending', 'instructions': 2497, 'load_preparation': 'ready'}
- `p-linked-entries-20261010/baseline.json`: functions[119].decode_failure=
- `p-linked-entries-20261010/baseline.json`: functions[119].failure=no observed caller ABI
- `p-linked-entries-20261010/baseline.json`: functions[119].status=unavailable

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 155 regular files and read 44 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [p-linked-entries-20261010.tar.gz.001.csv](p-linked-entries-20261010.tar.gz.001.csv).
