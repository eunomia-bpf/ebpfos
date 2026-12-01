# u-cpp-import-cut-20261005.tar.gz

Recorded 2026-10-10 from `results/u-cpp-import-cut-20261005.tar.gz`. Run date 2026-10-05 (name); workstream U; stored allocation 4,632,576 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md):

> The same C++ tool now emits the splitter's BTF FUNC inventory directly from
> the matching image (`--btf-functions`). The retained Python census runner
> invokes that mode, replacing its separate C BTF-name helper. On the pinned
> image it emitted 20,536 FUNC records, byte-identical to the previous helper's
> output. Re-running the C++ authority step reproduced all 18 kfunc entries,
> 3,205 fallback edges and 307 field rows byte for byte. A re-split of cohort
> root 1316 again produced a `get_random_u16` definition and marked it
> `compiled_denied_kfunc`. Raw output: `results/u-cpp-import-cut-20261005/`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-cpp-import-cut-20261005/btf-functions.txt`: __bpf_trace_bpf_xdp_link_attach_failed
- `u-cpp-import-cut-20261005/btf-functions.txt`: __bpf_trace_mm_vmscan_kswapd_reclaim_fail
- `u-cpp-import-cut-20261005/raw-fallback-targets.tsv`: rows=3252
- `u-cpp-import-cut-20261005/cut-one/functions.tsv`: rows=20895
- `u-cpp-import-cut-20261005/cut-one/functions.tsv`: numeric.internal_calls.count=20895
- `u-cpp-import-cut-20261005/orchestrated/native-btf-functions.txt`: trace_raw_output_percpu_alloc_percpu_fail
- `u-cpp-import-cut-20261005/orchestrated/native-btf-functions.txt`: tracefs_failed_creating
- `u-cpp-import-cut-20261005/orchestrated/native-btf-functions.txt`: tty_ldisc_failto

The extract contains 12,030 observation/field/table rows from 10 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 28 regular files and read 16 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [u-cpp-import-cut-20261005.tar.gz.001.csv](u-cpp-import-cut-20261005.tar.gz.001.csv), [u-cpp-import-cut-20261005.tar.gz.002.csv](u-cpp-import-cut-20261005.tar.gz.002.csv).
