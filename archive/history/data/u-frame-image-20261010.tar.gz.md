# u-frame-image-20261010.tar.gz

Recorded 2026-10-10 from `results/u-frame-image-20261010.tar.gz`. Run date 2026-10-10 (name); workstream U; stored allocation 4,722,688 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/lessons/descriptor-id-drift.md](../../../docs/lessons/descriptor-id-drift.md):

> The 2026-10-10 U control,
> 6e1e4d20,
> also separates missing image descriptors from an
> unimplemented lowering. WK's canonical image lacks the frame descriptors;
> 104 frozen rows stop at RETURNADDR. With the same frozen passes and clean
> L1 image #32 (`c8da94d59`, canonical configuration), three core bodies emit.
> Four-vCPU KVM resolves actual descriptor IDs 28053/28022, admits and executes
> both scalar observations, and rejects both attempted dereferences. JIT output
> contains the specified MOV instructions. Raw: `results/u-frame-image-20261010.tar.gz`.
> This is neither source-PC equality nor a WK admission gain; selecting this
> image requires fresh bindings and compilation, not reuse of canonical objects.

Recorded command/input/tool observations:

- `u-frame-image-20261010/kvm/linux-console.log.gz`: Booting from ROM...Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #32 SMP PREEMPT Sat Oct 10 02:47:42 UTC 2026

Observed results (source statements, including failed attempts):

- `u-frame-image-20261010/control-build.log`: tests/koperation-frame-image.cpp:40:33: error: non-constant-expression cannot be narrowed from type 'size_type' (aka 'unsigned long') to '__u32' (aka 'unsigned int') in initializer list [-Wc++11-narrowing]
- `u-frame-image-20261010/build.log`: 500 | sta  t585i | c# d_e_failnwea yDsE_FiInNlEi_nLeO CcKl_aGsUsA_R#D#__1n_aCmOeN#D#(_Xt. .c.l)a sCsO_N#C#A_TnEaNmAeT#E#(_DcEoFnIsNtEr_uLcOtCoKr_(G_UtAyRpDe_ 1*_lC)O N\D
- `u-frame-image-20261010/control-build.log`: 1 error generated.
- `u-frame-image-20261010/before.json`: kernel_status=
- `u-frame-image-20261010.tar.gz:artifact-counts`: regular_files=38
- `u-frame-image-20261010.tar.gz:artifact-counts`: member_bytes=106715614
- `u-frame-image-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=3

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 38 regular files and read 31 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-frame-image-20261010.tar.gz.001.csv](u-frame-image-20261010.tar.gz.001.csv).
