# sc-erased-producers-20261014

Recorded 2026-10-10 from `results/sc-erased-producers-20261014`. Run date 2026-10-14 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/ERASED-PRODUCERS-20261014.md](../../archive/experiments/sc-static-calls/ERASED-PRODUCERS-20261014.md):

> WK's current leading uncompiled SC callees are the mmap-lock iterators,
> reached by 188/186/185 BusyBox paths. M2's saved source graph separately gives
> the group overlapping reach of 1,577 CORE / 14,851 image / 839 BusyBox roots;
> these are dependencies, not marginal admission gains. No SC losses occur in
> the completed WK scope. Its headline remains **783 compiled / 92 own / 77
> closed of 1,012**; containing WK acceptance is pending.
>
> Raw paired queries, frozen C++ sources and failures are compressed under
> `results/sc-erased-producers-20261014/evidence.tar.gz`. No KVM or image round.
>
> LF publication preserves 2,129 parsed records; the staged refusal and readback
> are retained in `publication-check-repair.json.gz` under the same raw directory.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-erased-producers-20261014/key-data.csv.gz`: outcomes[0].verdict=
- `sc-erased-producers-20261014/key-data.csv.gz`: outcomes[1].verdict=
- `sc-erased-producers-20261014/key-data.csv.gz`: outcomes[2].verdict=
- `sc-erased-producers-20261014/key-data.csv.gz`: outcomes[2128].verdict=
- `sc-erased-producers-20261014/key-data.csv.gz`: outcomes[2129].verdict=pass
- `sc-erased-producers-20261014/summary.json.gz`: newly_admitted=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 13 regular files and read 11 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-erased-producers-20261014.001.csv](sc-erased-producers-20261014.001.csv).
