# m2-probe-debug-20261005.tar.gz

Recorded 2026-10-10 from `results/m2-probe-debug-20261005.tar.gz`. Run date 2026-10-05 (name); lane M2; stored allocation 209,027,072 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/m2-busybox-two-pipeline-20261005.md](../../../docs/history/m2-busybox-two-pipeline-20261005.md):

> - R's later callback route run substituted 30 separately built providers, exercised 27, and ran 1,128/55,025 traced calls compiled (2.0500%), with matching output, zero fallback/import calls and guest exit 0. Raw: `results/r-callback-route-20261005/matching-final/`; image `edca11712467dd8e910454b6f3c04a1e45f0b6ab7e0435c9821d39cb45aa8194`. This was still two pipelines.
> - M2's last legacy route run substituted 28, exercised 25, and ran 768/54,133 traced calls compiled (1.4187%), with matching output, zero fallback/import calls and guest exit 0. Raw: `results/m2-probe-debug-20261005/composed/`.
> - The interrupted legacy census is incomplete: its last checkpoint has 700/1,031 rows, 494 compiler passes, and no guest admission batches. No full-set result is assigned. Raw: `results/m2-probe-debug-20261005/cut/`. Eighty early emitted objects lost BTF because LLVM reported `DICompileUnit not listed in llvm.dbg.cu`; the line normalizer then rejected the absent `.BTF.ext`. Unverified census runner/recovery edits were reverted at the plan change.
> - The retained MC form-probe repair supplies a debug compile unit for typed effect declarations. Regression passes, all 580 inventory forms finish, and all old completed-prefix verdicts are unchanged. These are host diagnostics, not admissions. Raw: `results/m2-probe-debug-20261005/{test-mc-probe-debug.log,cut/full-output.tsv}`. Both host BTF readers also build with the updated field-access API; all 16 pinned KOperation IDs match.
> - The remaining legacy runner include-order fix is retained: `linux/bpf.h` precedes libbpf so its field-access type [context excerpt ends]

Recorded command/input/tool observations:

- `m2-probe-debug-20261005/composed/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #15 SMP PREEMPT Mon Oct  5 00:41:26 UTC 2026
- `m2-probe-debug-20261005/cut/work/4299/codegen.log`: !36171 = distinct !DICompileUnit(language: DW_LANG_C11, file: !8330, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !36172, retainedTypes: !36185, globals: !36497, splitDebugInlining: false, nameTableKind: None)
- `m2-probe-debug-20261005/cut/work/4299/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-probe-debug-20261005/cut/work/4299/optimized.bc -o /workspaces/repository/results/m2-probe-debug-20261005/cut/objects/4299.o

Observed results (source statements, including failed attempts):

- `m2-probe-debug-20261005/composed/console.log`: COMPOSED_RESULT selected=28 substituted=28 exercised=25 compiled_calls=768 fallbacks=0 native_imports=0 trace_calls=54133 native_trace_calls=40547 share=0.014187 first_divergence=-1
- `m2-probe-debug-20261005/run.log`: subprocess.CalledProcessError: Command '['sh', '/workspaces/repository/tools/componentizer/plan/koperation_image_ids.sh', '/workspaces/repository/.build/m2-busybox-canonical/image.bzImage']' returned non-zero exit status 1.
- `m2-probe-debug-20261005/composed/console.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `m2-probe-debug-20261005/composed/console.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `m2-probe-debug-20261005/composed/console.log`: libbpf: BTF loading error: -EINVAL
- `m2-probe-debug-20261005.tar.gz:artifact-counts`: member_bytes=1222612758
- `m2-probe-debug-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=12
- `m2-probe-debug-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=643

The extract contains 105,835 observation/field/table rows from 151 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 13,474 regular files and read 12,752 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- m2-probe-debug-20261005/minimal-output.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-probe-debug-20261005/image-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-probe-debug-20261005/full-output.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-probe-debug-20261005/cut/bound-pairs.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-probe-debug-20261005/cut/whole-ready-forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-probe-debug-20261005/cut/section-features.tsv: 768 rows disagree with the table header
- m2-probe-debug-20261005/cut/section-features.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m2-probe-debug-20261005.tar.gz.001.csv](m2-probe-debug-20261005.tar.gz.001.csv), [m2-probe-debug-20261005.tar.gz.002.csv](m2-probe-debug-20261005.tar.gz.002.csv), [m2-probe-debug-20261005.tar.gz.003.csv](m2-probe-debug-20261005.tar.gz.003.csv), [m2-probe-debug-20261005.tar.gz.004.csv](m2-probe-debug-20261005.tar.gz.004.csv), [m2-probe-debug-20261005.tar.gz.005.csv](m2-probe-debug-20261005.tar.gz.005.csv), [m2-probe-debug-20261005.tar.gz.006.csv](m2-probe-debug-20261005.tar.gz.006.csv), [m2-probe-debug-20261005.tar.gz.007.csv](m2-probe-debug-20261005.tar.gz.007.csv), [m2-probe-debug-20261005.tar.gz.008.csv](m2-probe-debug-20261005.tar.gz.008.csv), [m2-probe-debug-20261005.tar.gz.009.csv](m2-probe-debug-20261005.tar.gz.009.csv), [m2-probe-debug-20261005.tar.gz.010.csv](m2-probe-debug-20261005.tar.gz.010.csv), [m2-probe-debug-20261005.tar.gz.011.csv](m2-probe-debug-20261005.tar.gz.011.csv), [m2-probe-debug-20261005.tar.gz.012.csv](m2-probe-debug-20261005.tar.gz.012.csv).
