# u-effect-tags-20261005.tar.gz

Recorded 2026-10-10 from `results/u-effect-tags-20261005.tar.gz`. Run date 2026-10-05 (name); workstream U; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/u-imports/EFFECT-TAGS.md](../../archive/experiments/u-imports/EFFECT-TAGS.md):

> Clang 18.1.3 and the retained pahole 1.31 encoded a small fixture using the
> actual header. libbpf decoded three FUNC declaration tags:
> `context_acquire:lock`, `context_release:lock`, and
> `context_try_acquire:1:lock`; the GCC fixture also compiled with `-Werror`.
> Raw fixture, object, tags and tool identities are in
> `results/u-effect-tags-20261005.tar.gz`. This is a host BTF check, not a
> guest execution or a new callable kfunc.

Recorded command/input/tool observations:

- `u-effect-tags-20261005/versions.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `u-effect-tags-20261005.tar.gz:artifact-counts`: regular_files=4
- `u-effect-tags-20261005.tar.gz:artifact-counts`: member_bytes=4542
- `u-effect-tags-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_1=1

The extract contains 9 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 4 regular files and read 3 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-effect-tags-20261005.tar.gz.001.csv](u-effect-tags-20261005.tar.gz.001.csv).
