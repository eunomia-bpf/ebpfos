# u-imports-typed-entry-20261002.tar.gz

Recorded 2026-10-10 from `results/u-imports-typed-entry-20261002.tar.gz`. Run date 2026-10-02 (name); lane U; stored allocation 19,755,008 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/u-imports/P-STATE-ROOT-PROVENANCE.md](../../../experiments/u-imports/P-STATE-ROOT-PROVENANCE.md):

> These are 227 distinct retained IR names across 29 objects. The section is
> exact for 750 occurrences (56 in both BTF and ELF, 694 in ELF only). Another
> 38 use an LLVM numeric-suffix fallback; their exact ELF identity remains
> unproven. All 788 have at least a candidate section. The raw row-level table
> is `results/u-imports-typed-entry-20261002/state-roots.tsv`.

Recorded command/input/tool observations:

- `u-imports-typed-entry-20261002/debugfs-source/sources/fs/debugfs/file/command.txt`: clang -nostdinc -I/workspaces/repository/kernel/arch/x86/include -I./arch/x86/include/generated -I/workspaces/repository/kernel/include -I./include -I/workspaces/repository/kernel/arch/x86/include/uapi -I./arch/x86/include/generated/uapi -I/workspaces/repository/kernel/include/uapi -I./include/generated/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -include /workspaces/repository/kernel/include/linux/compiler_types.h
- `u-imports-typed-entry-20261002/kvm/guest.log`: [    0.000000] Linux version 7.1.8-00193-g72237ebe70b9-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #65 SMP PREEMPT_DYNAMIC Thu Oct  1 23:04:35 UTC 2026
- `u-imports-typed-entry-20261002/kvm/guest-syscall.log`: [    0.000000] Linux version 7.1.8-00193-g72237ebe70b9-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #65 SMP PREEMPT_DYNAMIC Thu Oct  1 23:04:35 UTC 2026

Observed results (source statements, including failed attempts):

- `u-imports-typed-entry-20261002/kvm/guest.log`: libbpf: prog 'ops_provider': failed to load: -22
- `u-imports-typed-entry-20261002/kvm/guest.log`: libbpf: failed to load object '/objects/debugfs-typed.o'
- `u-imports-typed-entry-20261002/state-roots.tsv`: rows=789
- `u-imports-typed-entry-20261002/tracefs-read-write-package/missing-file-methods.tsv`: rows=0
- `u-imports-typed-entry-20261002/tracefs-read-write-package/unsupported-methods.tsv`: rows=0
- `u-imports-typed-entry-20261002.tar.gz:artifact-counts`: member_bytes=55897369
- `u-imports-typed-entry-20261002.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=20
- `u-imports-typed-entry-20261002.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=3

The extract contains 4,317 observation/field/table rows from 15 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 247 regular files and read 115 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- u-imports-typed-entry-20261002/state-roots.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-typed-entry-20261002/empty-bound-pairs.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-imports-typed-entry-20261002.tar.gz.001.csv](u-imports-typed-entry-20261002.tar.gz.001.csv).
