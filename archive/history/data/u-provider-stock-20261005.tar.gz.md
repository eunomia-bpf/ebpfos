# u-provider-stock-20261005.tar.gz

Recorded 2026-10-10 from `results/u-provider-stock-20261005.tar.gz`. Run date 2026-10-05 (name); workstream U; stored allocation 16,384 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md):

> The C++ splitter and authority tool now also read the loader's direct
> `function/accepted` TSV. `accepted=1` is a real stock-verifier guest verdict;
> it needs no Python coverage conversion. The LLVM cut fixture exercises both
> readers. On the matching-image a306 load table, 17 accepted providers produce
> 50 exact target edges. None of the five roots whose first diagnostic is
> `too many different kernel function calls` has an accepted-provider edge, so
> those five programs remain above the unchanged verifier limit after this
> provider set is bound. This is a static edge comparison, not a fresh guest
> admission count. The next full round must measure any newly affected roots.
> Raw stock verdict, target and limit-root tables:
> `results/u-provider-stock-20261005.tar.gz`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-provider-stock-20261005/stock-loads.tsv`: counts.failure.native_kfunc_permission=332
- `u-provider-stock-20261005/stock-loads.tsv`: counts.failure.other_verifier_or_interleaved=189
- `u-provider-stock-20261005/limit-roots.tsv`: rows=5
- `u-provider-stock-20261005/provider-targets.tsv`: rows=50
- `u-provider-stock-20261005/stock-loads.tsv`: rows=758
- `u-provider-stock-20261005/stock-loads.tsv`: outcomes[755].failure=scalar_dereference
- `u-provider-stock-20261005/stock-loads.tsv`: outcomes[756].failure=other_verifier_or_interleaved
- `u-provider-stock-20261005/stock-loads.tsv`: outcomes[757].failure=other_verifier_or_interleaved

The extract contains 6,277 observation/field/table rows from 3 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 4 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [u-provider-stock-20261005.tar.gz.001.csv](u-provider-stock-20261005.tar.gz.001.csv).
