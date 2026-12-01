# pp-rebind-image-20261016-01

Recorded 2026-10-10 from `results/pp-rebind-image-20261016-01`. Run date 2026-10-16 (name); workstream PP. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/pp-process-versions/concurrent-analysis.md](../../archive/experiments/pp-process-versions/concurrent-analysis.md):

> Raw execution, worker source/binary, commands, verifier/JIT output and guest
> logs: `results/pp-concurrent-20261016-01/`. Exact reused image:
> `results/pp-rebind-image-20261016-01/bzImage.gz`; reused RT binaries and source
> snapshots: `results/pp-rebind-20261016-01/`. Identity remains Linux 7.1.8 #6,
> Clang/LLD18.1.3, CONFIG_NET=n, older pair-entry API and historical
> 2,048-subprogram cap. Policy graphs use two functions, verifying at 6/8
> instructions; this does not establish pristine upstream-budget admission.
> There is no whole-image batch or verifier/budget change. Native attachment
> and rebinding remain a diagnostic carrier; RT publication and policy bodies
> are verified eBPF, while page-cache/COW algorithms remain native Linux.
> General direct-call routing and integration into RT's full current workload
> remain open.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `pp-rebind-image-20261016-01/objtool.log.gz`: /workspaces/repository/.build/pp-rebind-20261016/vmlinux.o: warning: objtool: .eh_frame+0x4b44: data relocation to !ENDBR: bpf_selem_unlink_nofail+0x0
- `pp-rebind-image-20261016-01/objtool.log.gz`: /workspaces/repository/.build/pp-rebind-20261016/vmlinux.o: warning: objtool: .eh_frame+0x7ff80: data relocation to !ENDBR: tty_ldisc_failto+0x0
- `pp-rebind-image-20261016-01/objtool.log.gz`: /workspaces/repository/.build/pp-rebind-20261016/vmlinux.o: warning: objtool: .eh_frame+0x78c34: data relocation to !ENDBR: alps_passthrough_mode_v2+0x0
- `pp-rebind-image-20261016-01/objtool.log.gz`: /workspaces/repository/.build/pp-rebind-20261016/vmlinux.o: warning: objtool: .eh_frame+0x78e28: data relocation to !ENDBR: alps_passthrough_mode_v3+0x0
- `pp-rebind-image-20261016-01/image/linux-final-link.log.gz`: __tpstrtab_percpu_alloc_percpu_fail	67261	.rodata	879936	25	4553
- `pp-rebind-image-20261016-01/image/linux-final-link.log.gz`: __tpstrtab_x86_fpu_xstate_check_failed	67396	.rodata	875168	28	5341
- `pp-rebind-image-20261016-01/image/linux-zoffset-symbols.log.gz`: 0000000000326b80 t error

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 45 regular files and read 30 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [pp-rebind-image-20261016-01.001.csv](pp-rebind-image-20261016-01.001.csv), [pp-rebind-image-20261016-01.002.csv](pp-rebind-image-20261016-01.002.csv).
