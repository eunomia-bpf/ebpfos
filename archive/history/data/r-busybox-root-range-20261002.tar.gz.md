# r-busybox-root-range-20261002.tar.gz

Recorded 2026-10-10 from `results/r-busybox-root-range-20261002.tar.gz`. Run date 2026-10-02 (name); workstream R; stored allocation 14,888,960 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/busybox-root-memset.md](../../../docs/history/runtime-before-end-state/busybox-root-memset.md):

> `init_file` is the sole gained admission. No compiled object or admission was
> lost; no other failure class changed. Both runs used Clang/LLVM 18.1.3, the
> same linked IR and matching four-vCPU guest image (SHA-256
> `9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`),
> pass revision `2ede571f`, form table, KOperation IDs, and 4-KiB checked-root
> mode. The tested pass source is in candidate revision `b0e2e949b48e`.
> Raw coverage and two completed KVM guest logs:
> `results/r-busybox-root-memset-20261002/full/`. Previous control:
> `results/r-busybox-root-range-20261002/full/`.

Recorded command/input/tool observations:

- `r-busybox-root-range-20261002/full/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `r-busybox-root-range-20261002/full/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `r-busybox-root-range-20261002/full/work/6345/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/r-busybox-root-range-20261002/full/work/6345/abi.bc -o /workspaces/repository/results/r-busybox-root-range-20261002/full/objects/6345.o

Observed results (source statements, including failed attempts):

- `r-busybox-root-range-20261002/full/guests/0/guest.log`: libbpf: failed to find BTF for extern 'phys_base': -2
- `r-busybox-root-range-20261002/full/guests/0/guest.log`: OPEN_FAIL -2
- `r-busybox-root-range-20261002/full/whole-forms.tsv`: rows=52429
- `r-busybox-root-range-20261002/full/whole-forms.tsv`: counts.kind.module_asm=15375
- `r-busybox-root-range-20261002/full/whole-forms.tsv`: counts.kind.asm=32451
- `r-busybox-root-range-20261002.tar.gz:artifact-counts`: regular_files=1991
- `r-busybox-root-range-20261002.tar.gz:artifact-counts`: member_bytes=61445201
- `r-busybox-root-range-20261002.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=12

The extract contains 31,338 observation/field/table rows from 37 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 1,991 regular files and read 1,914 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [r-busybox-root-range-20261002.tar.gz.001.csv](r-busybox-root-range-20261002.tar.gz.001.csv), [r-busybox-root-range-20261002.tar.gz.002.csv](r-busybox-root-range-20261002.tar.gz.002.csv), [r-busybox-root-range-20261002.tar.gz.003.csv](r-busybox-root-range-20261002.tar.gz.003.csv), [r-busybox-root-range-20261002.tar.gz.004.csv](r-busybox-root-range-20261002.tar.gz.004.csv).
