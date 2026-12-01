# rt-admission-boundary-regression-20261012-01.tar.gz

Recorded 2026-10-10 from `results/rt-admission-boundary-regression-20261012-01.tar.gz`. Run date 2026-10-12 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/admission-analysis.md](../../archive/experiments/rt-component-runtime/admission-analysis.md):

> Final raw is `results/rt-admission-closure-20261012-06/`, untracked and compressed.
> Key CSV, complete observations and
> timing samples are below one megabyte each. They include
> failed attempts and the two regression runs:
> `results/rt-admission-boundary-regression-20261012-01/` and
> `results/rt-admission-drain-regression-20261012-01/`.
> `extract_admission.py` checks the complete native/compiled observations and
> extracts the actual verdicts, identities, admissions and timings.

Recorded command/input/tool observations:

- `rt-admission-boundary-regression-20261012-01/compiler-version.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `rt-admission-boundary-regression-20261012-01/boundary-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !21, globals: !23, splitDebugInlining: false, nameTableKind: None)
- `rt-admission-boundary-regression-20261012-01/boundary-ir.log.gz`: !98 = distinct !DICompileUnit(language: DW_LANG_C11, file: !99, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !100, retainedTypes: !1127, globals: !7631, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-admission-boundary-regression-20261012-01/boundary-ir.log.gz`: !1043 = !DIEnumerator(name: "___GFP_RETRY_MAYFAIL_BIT", value: 14)
- `rt-admission-boundary-regression-20261012-01/boundary-ir.log.gz`: !1044 = !DIEnumerator(name: "___GFP_NOFAIL_BIT", value: 15)
- `rt-admission-boundary-regression-20261012-01/compiler-record.json.gz`: compiler.loop-counts.so=39de9b6677851c44c48976ceee2b9e0987677c43ad0bb04cea29eef96cb4d5be
- `rt-admission-boundary-regression-20261012-01/lower-idioms.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-admission-boundary-regression-20261012-01/work/compiler/sections.so", "-load-pass-plugin=/workspaces/repository/results/rt-admission-boundary-regression-20261012-01/work/compiler/clamp.so", "-load-pass-plugin=/workspaces/repository/results/rt-admission-boundary-regression-20261012-01/work/compiler/fences.so", "-passes=u-section-conventions,ebpfos-user-pointer-clamp,ebpfos-hardware-fences,verify", "/workspaces/repository/results/rt-admission-boundary-regression-20261012-01/work/boundary-source.bc", "-o", "/workspaces/repository/results/rt-admission-boundary-regr
- `rt-admission-boundary-regression-20261012-01/boundary-ir.log.gz`: !97 = !DIDerivedType(tag: DW_TAG_member, name: "error", scope: !89, file: !6, line: 22, baseType: !22, size: 32, offset: 320)
- `rt-admission-boundary-regression-20261012-01/prepare-boundary.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-admission-boundary-regression-20261012-01/work/prepare.so", "-passes=ebpfos-component-elf,verify", "/workspaces/repository/results/rt-admission-boundary-regression-20261012-01/work/assembly-requirements.bc", "-o", "/workspaces/repository/results/rt-admission-boundary-regression-20261012-01/work/boundary-prepared.bc"], "rc": 0}
- `rt-admission-boundary-regression-20261012-01/native/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `rt-admission-boundary-regression-20261012-01/native/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 74 regular files and read 48 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-admission-boundary-regression-20261012-01/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-admission-boundary-regression-20261012-01/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-admission-boundary-regression-20261012-01/compiled/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-admission-boundary-regression-20261012-01/compiled/export.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-admission-boundary-regression-20261012-01/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-admission-boundary-regression-20261012-01/native/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-admission-boundary-regression-20261012-01/native/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-admission-boundary-regression-20261012-01/native/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [rt-admission-boundary-regression-20261012-01.tar.gz.001.csv](rt-admission-boundary-regression-20261012-01.tar.gz.001.csv).
