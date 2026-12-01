# lk-l1-components-20261004.tar.gz

Recorded 2026-10-10 from `results/lk-l1-components-20261004.tar.gz`. Run date 2026-10-04 (name); workstream LK; stored allocation 17,518,592 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/STATUS.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/STATUS.md):

> Raw: `results/lk-l1-components-20261004/policy-epochs-final/`
> (`console.log`, `summary.json`, image/object hashes); compilation:
> `policy-manifest-build/` (byte-identical to the tested `superblock-policy/`
> object, with selected M3 export/type contracts); global rejection:
> `superblock-visible-global-kvm/`.

Recorded command/input/tool observations:

- `lk-l1-components-20261004/superblock-mixed/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/lk-component-linker/route/component.bc -o /workspaces/repository/results/lk-l1-components-20261004/superblock-mixed/component.o
- `lk-l1-components-20261004/policy-manifest-build/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/lk-component-linker/route/component.bc -o /workspaces/repository/results/lk-l1-components-20261004/policy-manifest-build/component.o
- `lk-l1-components-20261004/superblock-static/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/lk-component-linker/route/component.bc -o /workspaces/repository/results/lk-l1-components-20261004/superblock-static/component.o

Observed results (source statements, including failed attempts):

- `lk-l1-components-20261004/superblock-global-kvm/console.log`: libbpf: prog 'lk_tracefs_d_revalidate_entry': BPF program load failed: -EINVAL
- `lk-l1-components-20261004/superblock-global-kvm/console.log`: libbpf: prog 'lk_tracefs_d_revalidate_entry': failed to load: -EINVAL
- `lk-l1-components-20261004/superblock-mixed-kvm/console.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `lk-l1-components-20261004/superblock-mixed-kvm/console.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `lk-l1-components-20261004/superblock-mixed-kvm/console.log`: stack depth 0+0+0
- `lk-l1-components-20261004.tar.gz:artifact-counts`: regular_files=181
- `lk-l1-components-20261004.tar.gz:artifact-counts`: member_bytes=47158905
- `lk-l1-components-20261004.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=7

The extract contains 1,557 observation/field/table rows from 31 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 181 regular files and read 165 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [lk-l1-components-20261004.tar.gz.001.csv](lk-l1-components-20261004.tar.gz.001.csv).
