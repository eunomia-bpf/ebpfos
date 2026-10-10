# m2-busybox-frontier-20261001.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/m2-busybox-frontier-20261001.tar.gz`. Run date 2026-10-01 (name); lane M2; stored allocation 155,648 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md):

> Raw per-function and exact-form rows: `/workspaces/repository/results/m2-busybox-frontier-20261001`.

From [docs/history/m2-busybox-set-precanonical.md](../../../docs/history/m2-busybox-set-precanonical.md):

> - Pinned kernel `72237ebe7` builds without `CONFIG_NET` or `CONFIG_BLOCK`; `scripts/build-busybox-kernel.sh` and `make kvm-test` passed. Raw checks: `results/busybox-netguard-20261001/`.
> - ACPI brings all four guest vCPUs online. The trace starts after `/init` mounts tracefs, covers the BusyBox command through shell return, and has zero overrun/drop on every CPU.
> - 1,239 distinct ftrace-visible functions executed; 1,077 exact-name joins to the earlier vmlinux LTO baseline, of which 145 compiled to BPF and 30 passed its stock verifier. Report: `experiments/m2-busybox-set/joined.md`; raw trace: `results/m2-busybox-set-20261001/`.
> - Exact-form frontier under the current strict KOperation table: 924/1,077 matched executed functions have an unmapped form in their same-IR direct-call closure; 51 have just one distinct unmapped form. The shared preflight pass agreed on every executed function. Report: `frontier.md`; raw: `results/m2-busybox-frontier-20261001/`.
> - Selected rerun with newer committed P/U passes and the strict KOperation table on the saved matching LTO image: 111/1,077 compiled, 29/1,077 passed the stock verifier in two real 4-vCPU KVM guest batches. Earlier baseline: 145/30. The 18 initially incomplete classifier rows were retried under the same pinned pass revision. Report: `current.md`; raw: `results/m2-busybox-current-20261001/`.
> - Matching-image BusyBox LTO build (kernel `860ca4a0`, Clang/LLVM 18.1.3) booted in 4-vCPU KVM. All 1,038 traced functions join to that image's IR; 76 compiled to BPF and 6 passed its stock verifier. Raw: `results/m2-busybox-same-image-20261002/`; report: `same-image.md`. LLVM's direct object path failed for the ready KOperations; the 76 ELFs used `llc` assembly plus `llvm-mc`, with raw failures retained.
> - Generic BTF line-record normalization in the whole-kernel driver preserves executable sections, BTF types and first source locations. Matching-image 4-vCPU KVM rerun: 1,038 joined, 76 BPF, 10 stock-verifier admissions (previously 6); no verifier regressions. Raw: `results/m2-busybox-btf-normalized-20261002/`; joined table: `btf-normalized.md`.
> - L1 proof expansion BTF bookkeeping fix `f1b88ef8f` validates original FUNC offsets then aligns temporary proof-image offsets. Real 4-vCPU KVM: all 7 former `func_info` stops reached later checks, 10/10 previously admitted objects still pass, malformed original offset rejected. Raw: `results/m2-kop-funcinfo-20261002/`; report: `kop-btf-sync.md`.
> - Clean pinned `f1b88ef8f` Clang LTO image and four-vCPU KVM trace/loader: 1,039 traced functions, all exact IR joins, 76 BPF, 10 stock-verifier admissions; no function-info layout stops. Raw: `results/m2-busybox-clean-census-20261002/`; table: `clean-pinned.md`.
> - L1 line-info timing fix `08c459978` validates submitted offsets before KOperation proof expansion. Four former line-info stops reach normal verifier checks; 10/10 admitted controls remain; malformed first line offset rejected in real 4-vCPU KVM. Raw: `results/m2-kop-line-trial-20261002/`; report: `kop-line-sync.md`.
> - Clean pinned `08c459978` Clang LTO image, traced and loaded in four-vCPU KVM: 976 executed names, all exact IR joins, 72 BPF, 10 admitted; 977 selected names including an untraced control yielded 73 BPF and 11 admissions. All ten earlier admitted controls pass; `__file_ref_put` is a new admission. Ten previous BTF line-metadata stops (four explicit `Invalid line_info`, six `Invalid insn code at line_info`) are cleared. Raw: `results/m2-busybox-clean-line-census-20261002/`; table: `clean-line-pinned.md`.
> - A recursive initializer-function closure trial grew three selected units past 11,000 definitions, reduced BPF emission among five traced roots from five to one, and produced no new admission; the trial change was removed. Raw: `results/m2-global-fptr-trial-20261002/`; report: `extern-closure.md`.
> - Fixed the global driver to read actual selected-unit `closure_defs` from its streamed split manifest. `__file_ref_put` now reports two [context excerpt ends]

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `m2-busybox-frontier-20261001/executed-frontier.tsv`: function	events	subsystem	baseline_failure	current_unmapped_forms	sole_form_sha256
- `m2-busybox-frontier-20261001/executed-frontier.tsv`: update_deadline	23	sched/time	codegen_failed	0
- `m2-busybox-frontier-20261001/generator/classes.tsv`: 48 data rows; columns: semantic_class, status, distinct_forms
- `m2-busybox-frontier-20261001/generator/candidates.tsv`: 123 data rows; columns: form_id, semantic_class, status, sites, components

The extract contains 179 observation/field/table rows from 2 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 6 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- m2-busybox-frontier-20261001/whole-form-catalog.tsv: structured text exceeds the preview; full table extraction pending
- m2-busybox-frontier-20261001/forms.tsv: structured text exceeds the preview; full table extraction pending
- m2-busybox-frontier-20261001/executed-frontier.tsv: structured text exceeds the preview; full table extraction pending
- m2-busybox-frontier-20261001/generator/lowering-table.tsv: structured text exceeds the preview; full table extraction pending

CSV extracts: [m2-busybox-frontier-20261001.tar.gz.key-001.csv](m2-busybox-frontier-20261001.tar.gz.key-001.csv).
