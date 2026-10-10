# docs-cleanup-v-checked-product-report-20261010.tar.gz

Recorded 2026-10-10 from `results/docs-cleanup-v-checked-product-report-20261010.tar.gz`. Run date 2026-10-10 (name); lane DOCS; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Raw: public results,
> original byte export (baseline admission; dense-view candidate withheld, 1,112 host pairs only),
> chained tables,
> nested tables,
> scalar ABI,
> packed tables,
> private returns,
> packed diagnostic,
> frozen reads.
> Full table/failures/exclusions/evidence descriptions.
> Preservation audit.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `original-report.md`: | Lower scalar checked products to modular multiplication/high-word limbs; keep overflow flags | Pending WK: `adjust_scalar_min_max_vals` lowers ten intrinsics and emits 1,701 slots; exact baseline fails four `__multi3` calls | 4,096 separate native/BPF KVM pairs, zero differences/six words; 64 signed-minimum × −1 cases; three globals admitted, 452 processed; 214,380 host pairs/exhaustive byte inputs |
- `original-report.md`: | Inline bound public aggregate results; retain exports/prototypes/write attribution | Pending WK: 36 recorded failures; `bpf_mkobj_ops` / `make_bad_inode` emit 174 slots each; standalone aggregate exports remain unsupported | 4,096 separate native/BPF KVM pairs, zero differences/six words, nested returns/volatile writes; containing global admitted, 38 processed; 18 host cases/1,024 native pairs |
- `original-report.md`: | Rule | Functions newly admitted | Differential test |
- `references.txt`: docs/lessons/extracted-global-definition.md:7:The 2026-10-10 public-result control recorded in [dd62a596](https://github.com/eunomia-bpf/ebpfos/commit/dd62a596) selected containing functions with `llvm-extract` but left `register_effect` as an external declaration. Libbpf rejected the missing BTF extern before any eBPF case ran. Selecting the global definition as well preserved its initializer and volatile accesses; corrected separate KVM runs matched 4,096 native/eBPF pairs. Failed and corrected logs, frozen source and commands are in `results/v-pure-results-20261010.tar.gz`; [rule report](../../experiments/v-verifier/WHOLE-IMAGE.m
- `references.txt`: docs/lessons/public-aggregate-call-binding.md:9:The nested public-helper control matched 4,096 separate native/eBPF KVM pairs, including volatile writes. Its scalar containing global admitted at 38 processed instructions. Host eligibility/effect controls also passed. Evidence: [rule table](../../experiments/v-verifier/WHOLE-IMAGE.md), `results/v-pure-results-20261010.tar.gz`, and the commit's `register_results.h` and tests. Full-image admission gains remained pending WK.
- `checks.json`: rule_table_row_count_unchanged=true

The extract contains 35 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [docs-cleanup-v-checked-product-report-20261010.tar.gz.001.csv](docs-cleanup-v-checked-product-report-20261010.tar.gz.001.csv).
