# px3-bootstrap-btf-kfunc-20261010-01

Recorded 2026-10-10 from `results/px3-bootstrap-btf-kfunc-20261010-01`. Run date 2026-10-10 (name); workstream PX3; stored allocation 2,019,328 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/native-abi/bootstrap-btf-kfunc/README.md](../../../experiments/proto/archive/native-abi/bootstrap-btf-kfunc/README.md):

> **Identity and raw path.** Source kernel
> `c8da94d597d1d356fc3af0563133a1d0b33c5308`; guest
> `Linux 7.1.8-px3-boot-btf #1 SMP PREEMPT`, built October 10 at 02:55:29 UTC
> with Clang/LLD 18.1.3 and pahole 1.25. BTF, full native Clang LTO and
> `BPF_JIT_ALWAYS_ON` are enabled; `CONFIG_EBPFOS=n`, with the existing
> `CONFIG_EBPFOS_KOPERATION=y` substrate present but unused by these components.
> Passing evidence is in `results/px3-bootstrap-btf-kfunc-20261010-02/`:
> compressed serial diagnostics, bytecode, ELF relocations, native overlay patch,
> config and build output, plus `summary.json` and the KVM command.
> `results/px3-bootstrap-btf-kfunc-20261010-01/build.log.gz` retains an initial
> native build failure from using the classic instruction member instead of
> `insnsi`; that attempt did not run a guest.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `px3-bootstrap-btf-kfunc-20261010-01/build.log.gz`: sta  t301i | c# d_e_failwnaeys __i_nalcinqeu cilrasess_#(#._.n.a)m e        #_#__act qculiarses_##_nsa_mce#t#x__cloonsctkr(u_c_tVoAr_A(R_GtSy_p_e)
- `px3-bootstrap-btf-kfunc-20261010-01/build.log.gz`: /workspaces/repository/.build/px3-bootstrap-btf-kfunc-20261010-01/source/kernel/px3_boot_probe.c:56:20: error: incompatible pointer types initializing 'struct bpf_insn *' with an expression of type 'struct sock_filter *' [-Werror,-Wincompatible-pointer-types]
- `px3-bootstrap-btf-kfunc-20261010-01/build.log.gz`: In file included from /workspaces/repository/.build/px3-bootstrap-btf-kfunc-20261010-01/source/kernel/panic.c:14:
- `px3-bootstrap-btf-kfunc-20261010-01/build.log.gz`: In file included from /workspaces/repository/.build/px3-bootstrap-btf-kfunc-20261010-01/source/kernel/panic.c:15:
- `px3-bootstrap-btf-kfunc-20261010-01/build.log.gz`: make: *** [Makefile:248: __sub-make] Error 2
- `px3-bootstrap-btf-kfunc-20261010-01:artifact-counts`: regular_files=11
- `px3-bootstrap-btf-kfunc-20261010-01:artifact-counts`: member_bytes=1977788

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 11 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [px3-bootstrap-btf-kfunc-20261010-01.001.csv](px3-bootstrap-btf-kfunc-20261010-01.001.csv).
