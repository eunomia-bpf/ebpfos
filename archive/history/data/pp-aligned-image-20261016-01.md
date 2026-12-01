# pp-aligned-image-20261016-01

Recorded 2026-10-10 from `results/pp-aligned-image-20261016-01`. Run date 2026-10-16 (name); workstream PP. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/pp-process-versions/aligned-analysis.md](../../archive/experiments/pp-process-versions/aligned-analysis.md):

> Raw image: `results/pp-aligned-image-20261016-01/`; paired execution:
> `results/pp-aligned-20261016-01/`. The focused build compiles two native C
> objects and uses ordinary Linux linking, with no whole-image eBPF batch or
> kernel/verifier/budget change. The retained stamp is Linux 7.1.8 #6,
> Clang/LLD18.1.3, CONFIG_NET=n, older pair-entry API and historical
> 2,048-subprogram cap; tiny graphs do not establish pristine upstream-budget
> admission. The removed borrowed BTF encoder was replaced by a fresh upstream
> pahole 1.31 build; exact source, binary/libraries, build output and version
> are retained with the image. The builder now requires its encoder path.
> The unchanged SDK remains in `results/pp-rt-image-20261016-04/native-sdk.tar.gz`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `pp-aligned-image-20261016-01/objtool.log.gz`: /workspaces/repository/.build/pp-aligned-20261016-01/native-image/vmlinux.o: warning: objtool: .eh_frame+0x4b44: data relocation to !ENDBR: bpf_selem_unlink_nofail+0x0
- `pp-aligned-image-20261016-01/objtool.log.gz`: /workspaces/repository/.build/pp-aligned-20261016-01/native-image/vmlinux.o: warning: objtool: .eh_frame+0x7ff80: data relocation to !ENDBR: tty_ldisc_failto+0x0
- `pp-aligned-image-20261016-01/objtool.log.gz`: /workspaces/repository/.build/pp-aligned-20261016-01/native-image/vmlinux.o: warning: objtool: .eh_frame+0x78c34: data relocation to !ENDBR: alps_passthrough_mode_v2+0x0
- `pp-aligned-image-20261016-01/objtool.log.gz`: /workspaces/repository/.build/pp-aligned-20261016-01/native-image/vmlinux.o: warning: objtool: .eh_frame+0x78e28: data relocation to !ENDBR: alps_passthrough_mode_v3+0x0
- `pp-aligned-image-20261016-01/image/linux-final-link.log.gz`: __tpstrtab_percpu_alloc_percpu_fail	67265	.rodata	879936	25	4553
- `pp-aligned-image-20261016-01/image/linux-final-link.log.gz`: __tpstrtab_x86_fpu_xstate_check_failed	67400	.rodata	875168	28	5341
- `pp-aligned-image-20261016-01/image/linux-zoffset-symbols.log.gz`: 00000000003270a0 t error

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 49 regular files and read 32 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [pp-aligned-image-20261016-01.001.csv](pp-aligned-image-20261016-01.001.csv), [pp-aligned-image-20261016-01.002.csv](pp-aligned-image-20261016-01.002.csv).
