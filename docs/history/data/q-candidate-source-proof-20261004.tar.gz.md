# q-candidate-source-proof-20261004.tar.gz

Recorded 2026-10-10 from `results/q-candidate-source-proof-20261004.tar.gz`. Run date 2026-10-04 (name); lane Q; stored allocation 8,192 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md](../../../docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md):

> The generated MC candidate table now marks each descriptor with an additional
> source requirement as `source_proof_required` instead of `ready`. This applies
> to standalone PUSHF64, CLI, POPF64, STI, scalar-address INVLPG, and the
> adjacent CR3 reload pair. It prevents a bound encoding alone from advertising
> an unproved source lowering, especially the unconditional CLI/STI region in
> `flush_tlb_mm_range` and arbitrary CR3 writes in `switch_mm_irqs_off`.
> The 39 generated candidates contain 19 `semantic_proof_needed`, six
> `source_proof_required`, and 14 `ready` rows. Nine generator and selected
> inventory checks pass; the generated live descriptor header remains byte
> identical to the pinned kernel header. Raw table:
> `results/q-candidate-source-proof-20261004/candidate-opcodes.tsv`.
> No native sequence, BPF object, or descriptor changed, so there was no new
> four-vCPU opcode batch or canonical rerun. **Measured movement: zero
> additional canonical roots unblocked, BPF compilations, stock-verifier
> admissions, or composed functions.**

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `q-candidate-source-proof-20261004/opcode-manifest.tsv`: rows=20
- `q-candidate-source-proof-20261004/opcode-manifest.tsv`: counts.mc_opcode.PAUSE=1
- `q-candidate-source-proof-20261004/opcode-manifest.tsv`: counts.mc_opcode.PUSHF64=1
- `q-candidate-source-proof-20261004/candidate-opcodes.tsv`: rows=40
- `q-candidate-source-proof-20261004.tar.gz:artifact-counts`: regular_files=3
- `q-candidate-source-proof-20261004.tar.gz:artifact-counts`: member_bytes=19236

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 3 regular files and read 3 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- q-candidate-source-proof-20261004/candidate-opcodes.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [q-candidate-source-proof-20261004.tar.gz.001.csv](q-candidate-source-proof-20261004.tar.gz.001.csv).
