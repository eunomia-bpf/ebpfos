# p-protected-call-df-20261012.tar.gz

Recorded 2026-10-10 from `results/p-protected-call-df-20261012.tar.gz`. Run date 2026-10-12 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/protected-call-df-20261012.md](../../../experiments/p-asm-files/protected-call-df-20261012.md):

> LLVM 18.1.3; native Linux 7.1.8 #10 and L1 #17, image `5595d6a577075294`.
> The family admits at 99 processed instructions, 296 JIT bytes, three
> subprograms. Final rebuilt plugins are byte-identical to executed producers.
> Real checks use raw canonical source units and WK's recorded recipe with
> identical before/after inputs; no original body is loaded. Native CALL faults
> and compiled hardware exception entry remain untested. Initial construction
> and premature-build diagnostic failures are retained.
> The initial shared-plan ownership refusal preceded staging; its P row is
> published separately after the foreign owner committed their hunk.
>
> Raw `results/p-protected-call-df-20261012/`, compressed after publication as
> `results/p-protected-call-df-20261012.tar.gz`; key CSV.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-protected-call-df-20261012/baseline-linked/intact.report.json`: functions[0].abi_failure=
- `p-protected-call-df-20261012/baseline-linked/intact.report.json`: functions[0].decode_failure=
- `p-protected-call-df-20261012/baseline-linked/intact.report.json`: functions[0].failure=
- `p-protected-call-df-20261012/originals/9834/before/assembly-report.json`: functions[0].decode_failure=
- `p-protected-call-df-20261012/originals/9834/before/assembly-report.json`: functions[0].failure=
- `p-protected-call-df-20261012/originals/9834/before/assembly-report.json`: functions[0].status=lifted

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 833 regular files and read 168 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- p-protected-call-df-20261012/baseline/features.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-protected-call-df-20261012/baseline-linked/features.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-protected-call-df-20261012/baseline-serial/features.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-protected-call-df-20261012/candidate/features.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-protected-call-df-20261012/candidate-linked/features.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [p-protected-call-df-20261012.tar.gz.001.csv](p-protected-call-df-20261012.tar.gz.001.csv).
