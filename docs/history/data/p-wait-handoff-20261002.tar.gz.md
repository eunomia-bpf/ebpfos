# p-wait-handoff-20261002.tar.gz

Recorded 2026-10-10 from `results/p-wait-handoff-20261002.tar.gz`. Run date 2026-10-02 (name); lane P; stored allocation 602,112 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/retired-experiments/p-planner/effect-classification/wait-handoff.md](../../../docs/history/retired-experiments/p-planner/effect-classification/wait-handoff.md):

> E2's call-site `must_lock` value is `-` at both eventfd sites, so this report
> does not establish a held lock precondition. The provider call set alone does
> not prove call ordering or that unlock and relock address the same lock.
> Linux's `do_wait_intr_irq` source uses `wq->lock` around an interruptible
> sleep; a component service still needs a typed wait-queue/entry binding,
> matching IRQ state, lock identity, and signal/return semantics. The field
> crossing counts, type audits and 337-candidate coverage are unchanged. Raw
> planner rerun: `results/p-wait-handoff-20261002/`. No guest execution or
> verifier admission is claimed.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-wait-handoff-20261002/raw/discovery.tsv`: rows=23084
- `p-wait-handoff-20261002/raw/discovery.tsv`: counts.kind.ops_table=8180
- `p-wait-handoff-20261002/raw/discovery.tsv`: counts.kind.callback_unresolved=3693
- `p-wait-handoff-20261002/generated/boundary-summary.tsv`: rows=4
- `p-wait-handoff-20261002.tar.gz:artifact-counts`: regular_files=28
- `p-wait-handoff-20261002.tar.gz:artifact-counts`: member_bytes=6776672

The extract contains 11,716 observation/field/table rows from 16 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 28 regular files and read 28 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- p-wait-handoff-20261002/raw/import-types/layouts/import-layout-checks.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-wait-handoff-20261002/raw/import-types/layouts/counts.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-wait-handoff-20261002/raw/import-types/import-dwarf-checks.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-wait-handoff-20261002/raw/import-types/counts.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-wait-handoff-20261002/raw/service-gap-objects.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-wait-handoff-20261002/raw/composition-edges.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-wait-handoff-20261002/generated/composition.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-wait-handoff-20261002/generated/service-gaps.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-wait-handoff-20261002.tar.gz.001.csv](p-wait-handoff-20261002.tar.gz.001.csv), [p-wait-handoff-20261002.tar.gz.002.csv](p-wait-handoff-20261002.tar.gz.002.csv).
