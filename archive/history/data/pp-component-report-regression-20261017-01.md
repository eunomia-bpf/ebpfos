# pp-component-report-regression-20261017-01

Recorded 2026-10-10 from `results/pp-component-report-regression-20261017-01`. Run date 2026-10-17 (name); workstream PP. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/pp-process-versions/component-analysis.md](../../archive/experiments/pp-process-versions/component-analysis.md):

> Raw evidence: `results/pp-component-host-20261017-01/`,
> `results/pp-component-worker-20261017-01/`,
> `results/pp-component-control-20261017-01/`,
> `results/pp-component-report-regression-20261017-01/`,
> `results/pp-component-image-20261017-01/` and
> `results/pp-component-kvm-20261017-01/{native,compiled}/`.
> Initial host builds are unexecuted diagnostics; the final worker uses disjoint
> data bytes. All 36 preceding generated tables reproduce byte-for-byte with the
> updated readers. Exact source, generated C, configured headers, relative
> includes, original LLVM, tools, objects, guest commands/logs and report inputs
> are retained. Attempts.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 3 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [pp-component-report-regression-20261017-01.001.csv](pp-component-report-regression-20261017-01.001.csv).
