# m2-inline-ready-20261003.tar.gz

Recorded 2026-10-10 from `results/m2-inline-ready-20261003.tar.gz`. Run date 2026-10-03 (name); workstream M2; stored allocation 36,139,008 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/net/BUSYBOX-ENTRY-CONTEXT.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/net/BUSYBOX-ENTRY-CONTEXT.md):

> Raw paths: `results/m2-inline-ready-20261003/full/` (first row),
> `results/m2-context-inline-20261003/full/` (second),
> `results/m2-context-final-20261003/full/` (third), and
> `results/m2-context-link-20261003/full/` (fourth). Each full run completed
> all selected functions and all its four-vCPU KVM guest batches reached
> `F_GUEST_END`. The final run loaded all 252 objects across 100/100/52
> cases. Generated assembly, guest initramfs copies, and guest filesystem
> copies were removed after retaining raw logs and objects to conserve disk.

Recorded command/input/tool observations:

- `m2-inline-ready-20261003/full/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026
- `m2-inline-ready-20261003/full/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026
- `m2-inline-ready-20261003/full/guests/2/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026

Observed results (source statements, including failed attempts):

- `m2-inline-ready-20261003/full/guests/0/guest.log`: libbpf: failed to find BTF for extern 'phys_base': -2
- `m2-inline-ready-20261003/full/guests/0/guest.log`: OPEN_FAIL -2
- `m2-inline-ready-20261003/full/whole-forms.tsv`: rows=52639
- `m2-inline-ready-20261003/full/whole-forms.tsv`: counts.kind.module_asm=15511
- `m2-inline-ready-20261003/full/whole-forms.tsv`: counts.kind.asm=32515
- `m2-inline-ready-20261003.tar.gz:artifact-counts`: member_bytes=117661528
- `m2-inline-ready-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=8
- `m2-inline-ready-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=249

The extract contains 49,046 observation/field/table rows from 43 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 4,311 regular files and read 4,038 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m2-inline-ready-20261003.tar.gz.001.csv](m2-inline-ready-20261003.tar.gz.001.csv), [m2-inline-ready-20261003.tar.gz.002.csv](m2-inline-ready-20261003.tar.gz.002.csv), [m2-inline-ready-20261003.tar.gz.003.csv](m2-inline-ready-20261003.tar.gz.003.csv), [m2-inline-ready-20261003.tar.gz.004.csv](m2-inline-ready-20261003.tar.gz.004.csv), [m2-inline-ready-20261003.tar.gz.005.csv](m2-inline-ready-20261003.tar.gz.005.csv).
