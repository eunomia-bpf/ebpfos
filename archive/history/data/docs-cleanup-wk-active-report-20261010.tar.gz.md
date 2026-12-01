# docs-cleanup-wk-active-report-20261010.tar.gz

Recorded 2026-10-10 from `results/docs-cleanup-wk-active-report-20261010.tar.gz`. Run date 2026-10-10 (name); workstream DOCS; stored allocation 8,192 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-wk-whole-kernel-rounds.md](../../../docs/history/2026-10-10-wk-whole-kernel-rounds.md):

> **Open:** missing bodies/bindings/open edges; all-eBPF execution; single-rule whole-image timing. Completed diagnostics. Per-CPU owner labels corrected to U; measured counts unchanged. P9 cache: 70 tests pass; active compilation complete, load preparation active. Single-pass timing follows with compilation/preparation/verdict/audit phases. Rebuildable compressed cache uses host scratch; raw stays on shared disk. Two-function KVM timing: cold 1.864s, warm 0.009s (bounded control). 12 unchanged load preparations: 1.584s; exact ELF matches, zero compiler/KVM calls (bounded). WK is the sole full-run owner.
>
> Full report and rounds. Preservation audit.
>
>
> ## Three-function stock follow-up report before condensation

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `original-report.md`: Active `wk-20261010T001808Z`: compilation audited **13851/20,965**, delta **-42 (17 gained/59 lost)** against the last completed run. 58 losses need typed CPU/context storage binding (P); one exceeds BPF stack (U). Eight previously admitted and five previously closure-complete functions now fail compilation. Stock admission and closure verdicts remain pending. [Full compiler cause rank](../../results/wk-20261010T001808Z/compiler-clusters.json.gz). [Compile delta and names](../../results/wk-20261010T001808Z/compiler-function-delta.json.gz); [independent ELF audit](../../results/wk-20261010T001808Z/compiled-object-audit.json.gz).
- `original-report.md`: | types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2168 | SC |
- `original-report.md`: Last completed run: compiled **13893/20,965**; own-body admitted **2829/20,965**; closure-complete **2602/20,965**. All-eBPF boot/BusyBox untested.
- `original-report.md`: Delta from previous full run on the same IR/BTF/guest image: compiled +0 (0 gained/0 lost); own-body admitted +20 (21 gained/1 lost); closure-complete +18 (18 gained/0 lost). No per-rule attribution.
- `references.txt`: docs/lessons/report-timing-page-budget.md:7:On 2026-10-10 [d441662f](https://github.com/eunomia-bpf/ebpfos/commit/d441662f) records a saved-full-report layout control: appending timing produced 804 words and 42 lines, exceeding the publication helper’s page limit. The repair puts timing in the existing cache paragraph, keeps cause ranks and named blockers on the page, and leaves examples and idiom/diagnostic breakdowns in the compressed summary. `results/wk-20261010T001808Z/report-layout-control.json.gz` contains explicitly synthetic timing inputs; [the layout test](../../tools/eval/whole_image/test_cache.py) asserts that the p
- `docs-cleanup-wk-active-report-20261010.tar.gz:artifact-counts`: regular_files=4
- `docs-cleanup-wk-active-report-20261010.tar.gz:artifact-counts`: member_bytes=13466

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [docs-cleanup-wk-active-report-20261010.tar.gz.001.csv](docs-cleanup-wk-active-report-20261010.tar.gz.001.csv).
