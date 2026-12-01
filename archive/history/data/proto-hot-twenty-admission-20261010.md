# proto-hot-twenty-admission-20261010

Recorded 2026-10-10 from `results/proto-hot-twenty-admission-20261010`. Run date 2026-10-10 (name); workstream PROTO; stored allocation 1,359,872 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/performance/hot-twenty-admission/README.md](../../../experiments/proto/archive/performance/hot-twenty-admission/README.md):

> What it teaches: the functions covering 59,219 (55.1%) of this trace's entries
> are memory management, allocation and locking; instruction count alone cannot
> predict their performance while their executable closures are unavailable.
> The hex-conversion control remains an actual scalar
> code-quality measurement, with a different and explicitly narrower scope.
> This prototype reports compiler/load evidence and does not fix WK failures.
>
> Raw: `results/proto-hot-twenty-admission-20261010/`, compressed profile selection,
> rows, boundary data, compiler logs, and `kvm/0.tar.gz` / serial. Full retained
> native trace remains at its canonical path and was not copied.
>
> ```sh
> python3 experiments/proto/archive/performance/hot-twenty-admission/run.py \
>   --compiler .build/wk-whole-kernel/20261010T001808Z \
>   --inventory results/wk-20261010T001808Z/functions.tsv.gz \
>   --boundaries .build/proto-core-verifier-size/boundaries \
>   --out results/proto-hot-twenty-repeat
> ```

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-hot-twenty-admission-20261010/rows.json.gz`: [4].failed_subprogram=null
- `proto-hot-twenty-admission-20261010/rows.json.gz`: [7].failed_subprogram=null
- `proto-hot-twenty-admission-20261010/rows.json.gz`: [0].admitted=false
- `proto-hot-twenty-admission-20261010/rows.json.gz`: [1].admitted=false
- `proto-hot-twenty-admission-20261010/rows.json.gz`: [2].admitted=false
- `proto-hot-twenty-admission-20261010/native-profile-selection.json.gz`: functions[19].first_failure=
- `proto-hot-twenty-admission-20261010:artifact-counts`: regular_files=135
- `proto-hot-twenty-admission-20261010:artifact-counts`: member_bytes=769496

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 135 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [proto-hot-twenty-admission-20261010.001.csv](proto-hot-twenty-admission-20261010.001.csv).
