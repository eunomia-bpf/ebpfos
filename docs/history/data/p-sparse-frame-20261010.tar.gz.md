# p-sparse-frame-20261010.tar.gz

Recorded 2026-10-10 from `results/p-sparse-frame-20261010.tar.gz`. Run date 2026-10-10 (name); lane P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/BATCH.md](../../../experiments/p-asm-files/BATCH.md):

> Correlated-frame raw/CSV:
> `results/p-sparse-frame-20261010/` retains all-120 lifting, scoped WK `132432`
> stages for only the new definition and its actual C caller, host controls,
> failed diagnostic overlays and separate native/BPF KVM runs. LLVM 18.1.3;
> canonical IR/ELF/BTF read in place. Argument 3 `64,65537)` comes from the
> actual guarded `sha256_finup_2x` call; its native caller separately establishes
> the upper register bits. Unknown calls retain the independent declaration.
> No whole-image backend/load run here; WK's next fresh preparation consumes
> the rule and supplies the headline. Latest completed replay `155611` has
> 13,932 compiled/2,909 admitted/2,695 closed, no P-owned admission loss.
> Canonical `2d3e88d9f` admits the representative but lacks syscall test-run
> support; execution uses existing L1 `070ca0e24`, unchanged stock limits.
> The rejected variable-length and merged-call tests and the standalone
> jump-threading proxy crash are retained separately. The reported differential
> covers eight literal lengths, not general variable-stack admission.
> Canonical stock KVM/LLVM 18.1.3, unchanged limits; no original body executed.
> The later `results/wk-20261010T152947Z/assembly-report.json.gz` picked up
> restored source objects: **29 definitions/47 aliases/44 unavailable**.
> WK stopped that replay before KVM because its generated input changed;
> [repair and evidence.
> Those partial results establish no full-run gain.
> The retain [context excerpt ends]

Recorded command/input/tool observations:

- `p-sparse-frame-20261010/bound-scope-missing-catalog.log`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/p-sparse-frame-20261010/product/bindings.so -load-pass-plugin=/workspaces/repository/.build/p-sparse-frame-20261010/product/batch.so -passes=ebpfos-koperation-bindings,ebpfos-asm-file-batch,verify results/p-sparse-frame-20261010/source-scope.bc -o results/p-sparse-frame-20261010/bound-source-scope.bc

Observed results (source statements, including failed attempts):

- `p-sparse-frame-20261010/all-120.json`: failure_clusters.REP MOVSB exception recovery requires its image descriptor=1
- `p-sparse-frame-20261010/all-120.json`: failure_clusters.call requires a linked scalar C register ABI=1
- `p-sparse-frame-20261010/all-120.json`: failure_clusters.exception recovery required at offset 3: type/data 1, fixup section .entry.text offset 5196=1
- `p-sparse-frame-20261010/probe.json`: [0].bounded_failure=indexed local memory access lacks a proved frame bound at pc.2042
- `p-sparse-frame-20261010/proxy-probe.json`: [0].baseline_failure=indexed local memory access lacks a proved frame bound at pc.2042
- `p-sparse-frame-20261010/proxy-probe.json`: [0].bounded_failure=indexed local memory access lacks a proved frame bound at pc.2042

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 213 regular files and read 146 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- p-sparse-frame-20261010/key-data.csv: no unambiguous named header; cells retained by position, column meanings need review
- p-sparse-frame-20261010/thread-probe.json: JSON parsing failed; preserved diagnostic lines only
- p-sparse-frame-20261010/thread-trace.json: JSON parsing failed; preserved diagnostic lines only

CSV extracts: [p-sparse-frame-20261010.tar.gz.001.csv](p-sparse-frame-20261010.tar.gz.001.csv).
