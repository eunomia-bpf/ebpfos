# sc-public-effect-guards-20261014

Recorded 2026-10-10 from `results/sc-public-effect-guards-20261014`. Run date 2026-10-14 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/PUBLIC-EFFECT-GUARDS-20261014.md](../../archive/experiments/sc-static-calls/PUBLIC-EFFECT-GUARDS-20261014.md):

> Producer scope, write deltas and controls.
> LLVM 18.1.3; same WK assembly IR/BTF in both arms. WK retired the derivative
> after both queries; the initial hash readback and completed outputs remain.
> The 20,577 unread
> definitions keep target sets open; no KVM or entry execution was performed.
> Compressed commands, source snapshots and paired outputs:
> `results/sc-public-effect-guards-20261014/evidence.tar.gz`.
> WK owns containing admission, barrier-table and closure counts.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-public-effect-guards-20261014/key-data.csv.gz`: outcomes[0].admitted=
- `sc-public-effect-guards-20261014/key-data.csv.gz`: outcomes[1].admitted=
- `sc-public-effect-guards-20261014/key-data.csv.gz`: outcomes[2].admitted=
- `sc-public-effect-guards-20261014/key-data.csv.gz`: outcomes[444].admitted=
- `sc-public-effect-guards-20261014/key-data.csv.gz`: outcomes[445].admitted=
- `sc-public-effect-guards-20261014/key-data.csv.gz`: outcomes[446].admitted=

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-public-effect-guards-20261014.001.csv](sc-public-effect-guards-20261014.001.csv).
