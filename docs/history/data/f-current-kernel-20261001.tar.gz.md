# f-current-kernel-20261001.tar.gz

Recorded 2026-10-10 from `results/f-current-kernel-20261001.tar.gz`. Run date 2026-10-01 (name); lane F; stored allocation 21,712,896 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/f-native-entries/README.md](../../../docs/history/toolchain-before-end-state/f-native-entries/README.md):

> `results/f-current-kernel-20261001/` contains the four-vCPU KVM run on the
> repository's Linux 7.1.8+ image. `per-function.tsv` has one row per mode and
> function, with first failure, verifier instructions processed when available,
> and generated ELF instruction count. `guest.log` is the raw libbpf/verifier
> output; `aggregate.json` holds counts. `results/f-final-20261001/` repeats the
> objects on upstream Linux 7.1.8. LLVM is Ubuntu clang 18.1.3.

Recorded command/input/tool observations:

- `f-current-kernel-20261001/guest.log`: [    0.000000] Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #18 SMP PREEMPT_DYNAMIC Thu Oct  1 10:03:08 UTC 2026

Observed results (source statements, including failed attempts):

- `f-current-kernel-20261001/guest.log`: OPEN_FAIL -95
- `f-current-kernel-20261001/guest.log`: libbpf: failed to find BTF for extern 'refcount_warn_saturate' [28] section: -2
- `f-current-kernel-20261001/qemu-exit-code.txt`: 1
- `f-current-kernel-20261001/guest.log`: [    1.451599] i2c i2c-0: Memory type 0x07 not supported yet, not instantiating SPD
- `f-current-kernel-20261001/guest.log`: [    1.865341] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `f-current-kernel-20261001.tar.gz:artifact-counts`: regular_files=148
- `f-current-kernel-20261001.tar.gz:artifact-counts`: member_bytes=37620426
- `f-current-kernel-20261001.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=128

The extract contains 3,260 observation/field/table rows from 4 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 148 regular files and read 8 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- f-current-kernel-20261001/per-function.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [f-current-kernel-20261001.tar.gz.001.csv](f-current-kernel-20261001.tar.gz.001.csv).
