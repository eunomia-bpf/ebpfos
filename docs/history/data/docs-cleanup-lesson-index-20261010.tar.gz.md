# docs-cleanup-lesson-index-20261010.tar.gz

Recorded 2026-10-10 from `results/docs-cleanup-lesson-index-20261010.tar.gz`. Run date 2026-10-10 (name); lane DOCS; stored allocation 28,672 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/README.md](../../../docs/history/README.md):

> Follow-up: five additional planner trial directories (18 files) archived; V’s rule table condensed from 518 to 498 words with its full original retained. Compressed preservation and reference checks. No experiments reran.
>
> 5 existing prototype lessons restored to the grouped lesson index; source files unchanged. Index preservation and link checks.
>
> Index condensation audit.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `original-lessons.md`: - [Assembly spelling is not an instruction semantics](lessons/exact-text-assembly.md) — Exact-text rules gave tiny gains and failed to cover operand, flag and section behavior.
- `original-lessons.md`: - [Lifting vector code exposed BPF stack limits](lessons/assembly-stack-and-vectors.md) — Emitted IR was progress, but large private frames still failed stock-scale compilation.
- `original-lessons.md`: - [Feature selection and the native oracle had to match the guest](lessons/configured-machine-features.md) — Configured alternatives and unsupported AVX instructions limited conclusions.
- `current-lessons.md`: - [The guest root did not provide a writable mountpoint parent](lessons/guest-mountpoint-parent.md) — The portal preflight failed before either controller when it tried to create a directory under /mnt.
- `current-lessons.md`: - [Adding kernel views before the core was admitted](lessons/scope-before-core.md) — Per-process kernel design widened scope before shared kernel dependencies compiled.
- `current-lessons.md`: - [New rules accumulated while old admissions regressed](lessons/regressions-before-new-rules.md) — Broad pass cleanup and changed contracts could invalidate formerly admitted bodies.

The extract contains 58 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [docs-cleanup-lesson-index-20261010.tar.gz.001.csv](docs-cleanup-lesson-index-20261010.tar.gz.001.csv).
