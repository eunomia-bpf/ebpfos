# u-imports-p-live-20261001.tar.gz

Recorded 2026-10-10 from `results/u-imports-p-live-20261001.tar.gz`. Run date 2026-10-01 (name); lane U; stored allocation 36,864 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md):

> Four objects still emit BPF ELF after the ramfs expansion. A real four-vCPU
> KVM guest (Linux `7.1.8-00168-g8d3607b8e544-dirty`, image SHA-256
> `94de0acf10766dd424c260c1ff353965a514fc514f98757d74854bcc47d2d680`)
> tried all four: two stop at
> missing external BTF, one at a missing program type, and one loads an object
> with no recognized program. **Zero programs reached the stock verifier; no
> component ran or took over.** Arena compat would provide isolation, not
> verification. Raw output: `results/u-imports-p-live-20261001/`,
> `results/u-imports-live-providers-20261001/`,
> `results/u-imports-auto-20261001/`,
> `results/u-imports-auto-frontier-20261001/`, and
> `results/u-imports-auto-kvm-20261001/guest.log`.
> The guest image was built after P's Clang IR snapshot; full layout parity
> between them was not re-established in this trial.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-imports-p-live-20261001/classes.tsv`: rows=175
- `u-imports-p-live-20261001/classes.tsv`: counts.btf_status.needs_pointer_provenance=137
- `u-imports-p-live-20261001/classes.tsv`: counts.btf_status.no_func_btf=13
- `u-imports-p-live-20261001/bindings.tsv`: rows=347
- `u-imports-p-live-20261001.tar.gz:artifact-counts`: regular_files=44
- `u-imports-p-live-20261001.tar.gz:artifact-counts`: member_bytes=147192

The extract contains 3,928 observation/field/table rows from 5 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 44 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- u-imports-p-live-20261001/counts.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-p-live-20261001/bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-imports-p-live-20261001.tar.gz.001.csv](u-imports-p-live-20261001.tar.gz.001.csv).
