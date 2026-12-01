# rt-vma-layout-20261014-01

Recorded 2026-10-10 from `results/rt-vma-layout-20261014-01`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/vma-layout-analysis.md](../../archive/experiments/rt-component-runtime/vma-layout-analysis.md):

> - `results/rt-vma-layout-20261014-01/`: host generation refuses the empty
>   `mm_cid` record before any guest.
> - `results/rt-vma-layout-20261014-02/`: the old bitfield-negative assertion
>   stops the host regression; the new supported behavior gets positive controls.
> - `results/rt-vma-layout-20261014-03/`: an orchestration tuple error stops
>   before schema generation or any guest.
> - `results/rt-vma-layout-20261014-04/`: contract extraction refuses the
>   declaration-only storage root omitted from emitted BTF. Strong owned-map
>   definitions repair it; no contract check is relaxed.
> - `results/rt-vma-layout-20261014-05/`: both final guests pass. It also retains
>   host repair notes, the later dentry C comparison and final extraction.
> - `results/rt-vma-layout-regression-20261014-01/`: both fresh regression guests
>   pass with complete preceding histories, executable objects and contracts.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `rt-vma-layout-20261014-01/open-selection.json.gz`: [0].failed_subprogram=null
- `rt-vma-layout-20261014-01/open-selection.json.gz`: [1].failed_subprogram=null
- `rt-vma-layout-20261014-01/compiler-record.json.gz`: compiler.loop-counts.so=bf18632e73ea107a12093662bb8ab787557838649cc8dc27cdb582790914d5e1
- `rt-vma-layout-20261014-01/open-selection.json.gz`: [0].admitted=true
- `rt-vma-layout-20261014-01/runner-stdout.log.gz`: RuntimeError: generate-migration: unsupported member extent: .state.mm.mm_cid size=0 offset=928
- `rt-vma-layout-20261014-01/generate-migration.log.gz`: unsupported member extent: .state.mm.mm_cid size=0 offset=928
- `rt-vma-layout-20261014-01/failure.log.gz`: RuntimeError: generate-migration: unsupported member extent: .state.mm.mm_cid size=0 offset=928

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 104 regular files and read 38 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-vma-layout-20261014-01.001.csv](rt-vma-layout-20261014-01.001.csv).
