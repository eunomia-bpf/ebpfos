# rt-protection-group-20261014-01

Recorded 2026-10-10 from `results/rt-protection-group-20261014-01`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/protection-group-analysis.md](../../archive/experiments/rt-component-runtime/protection-group-analysis.md):

> - `results/rt-protection-selection-20261014-01/`: selecting only the two roots
>   leaves `vma_fs_can_writeback` as an unresolved import. No guest execution.
>   The next selection includes all three original members and retains globals.
> - `results/rt-protection-selection-20261014-02/`: closed selection and header
>   probe; a host C check rejects assigning an integer to `vma_flags_t`.
>   The fixture uses its real `__vma_flags[0]` word. This does not change the
>   original const `vm_flags` source declaration or function write contracts.
> - `results/rt-protection-group-20261014-01/`: a stale copied fixture type list
>   requests a nonexistent `protection_struct`; host header generation refuses
>   before any guest. The final runner names all seven actual source records.
> - `results/rt-protection-group-20261014-02/`: separate KVM histories match 144
>   requests and all switching/rollback controls. The independent model covers
>   three positive nested write-notify decisions, but all direct predicate
>   returns are false. This coverage gap leads to valid original-table seeds
>   in addition to arbitrary-bit seeds. The initial failed fixture declaration
>   and corrected source are both retained; the corrected C was captured before
>   the runner compiled its entries. A reporting assertion initially expected
>   an independent receipt for the private helper; the actual log verifies it
>   in caller context, so the report requires the two real global-root receipts.
> - `results/rt-protection-group-20261014-03/`: final separate pair, including
>   both direct predicate results and complete independent reconstru [context excerpt ends]

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `rt-protection-group-20261014-01/open-selection.json.gz`: [0].failed_subprogram=null
- `rt-protection-group-20261014-01/open-selection.json.gz`: [1].failed_subprogram=null
- `rt-protection-group-20261014-01/compiler-record.json.gz`: compiler.loop-counts.so=bf18632e73ea107a12093662bb8ab787557838649cc8dc27cdb582790914d5e1
- `rt-protection-group-20261014-01/open-selection.json.gz`: [0].admitted=true
- `rt-protection-group-20261014-01/runtime-compiler-record.json.gz`: compiler.loop-counts.so=39de9b6677851c44c48976ceee2b9e0987677c43ad0bb04cea29eef96cb4d5be
- `rt-protection-group-20261014-01/fixture-types.log.gz`: LLVM ERROR: missing fixture type
- `rt-protection-group-20261014-01/failure.log.gz`: RuntimeError: fixture-types: LLVM ERROR: missing fixture type

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 77 regular files and read 24 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-protection-group-20261014-01.001.csv](rt-protection-group-20261014-01.001.csv).
