# v-container-inputs-20261014.tar.gz

Recorded 2026-10-10 from `results/v-container-inputs-20261014.tar.gz`. Run date 2026-10-14 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/CONTAINER-INPUTS-20261014.md](../../../experiments/v-verifier/CONTAINER-INPUTS-20261014.md):

> CSV cites `results/v-container-inputs-20261014/`:
> final twenty KVM triplets in `kvm/4.tar.gz`, preceding failed attempts compressed,
> selected sources/tools/commands in `checks.tar.gz`. LLVM18.1.3, checker215e4ffe8,
> existing image `ac5d7d2dde96`; both arms use identical retained compiler plugins,
> native boundary, image and generated source-write table. Selected source comes
> from WK's current prepared IR in place. This is measurement repair, not a new
> whole-image run or replacement execution.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-container-inputs-20261014/key.csv`: outcomes[16].verdict=rejected
- `v-container-inputs-20261014/key.csv`: outcomes[17].verdict=rejected
- `v-container-inputs-20261014/key.csv`: outcomes[0].verdict=not_checked
- `v-container-inputs-20261014/key.csv`: outcomes[1].verdict=not_checked
- `v-container-inputs-20261014/key.csv`: outcomes[2].verdict=not_checked
- `v-container-inputs-20261014/key.csv`: outcomes[30].verdict=
- `v-container-inputs-20261014/key.csv`: outcomes[31].verdict=
- `v-container-inputs-20261014/key.csv`: outcomes[32].verdict=

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 37 regular files and read 9 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-container-inputs-20261014.tar.gz.001.csv](v-container-inputs-20261014.tar.gz.001.csv).
