# u-loop-normalization-20261009.tar.gz

Recorded 2026-10-10 from `results/u-loop-normalization-20261009.tar.gz`. Run date 2026-10-09 (name); workstream U; stored allocation 102,400 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md):

> | Rule | Functions newly admitted | Differential test |
> | --- | --- | --- |
> | Existing closed record/link writer, core `init_rt_rq` (no new rule) | Recorded WK store rejection → **one targeted canonical-stock named admission / complete load**, 1,664-byte writable argument; **full WK delta pending** | **Incomplete**: separate native KVM completed 4,096 cases; matching L1 admitted the eBPF body, but the runner requested the wrong BTF name before execution (**zero eBPF cases**). 208 observations / 42 windows prepared. Failed attempts retained. Raw: `results/u-self-links-20261009.tar.gz`; summary: `results/u-self-links-20261009/summary.json`. New narrow contracts frozen while testing the maintainer-approved typed-object memory model. |
> | Retire per-variable CPU arrays; retain original Linux section and CPU-index signatures | **0 new functions**. Canonical stock four-vCPU KVM accepts the actual `.data..percpu` but rejects its pointer producer BTF (`Invalid type_id`); typed-base read/write admission is **open**. Standard kfunc returned-memory bounds start at the returned address, whereas GS returns a relocation delta; relabeling it would be unsound. No replacement representation; GS sites remain unresolved. **WK retirement delta pending** | **Not run: prerequisite failed.** Load-only controls: existing `this_cpu_off` read admitted, write rejected read-only, delta dereference rejected scalar. Assembly pass builds; seven host suites pass, including unchanged original scheduler bodies/signatures and ordinary-memory controls. Raw: `results/u-percpu-base-20261009.tar.gz`; summary: `resu [context excerpt ends]

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-loop-normalization-20261009/wk-confirmation.json`: totals.statuses.libbpf_failure=9491
- `u-loop-normalization-20261009/wk-confirmation.json`: totals.statuses.verifier_failure=1141
- `u-loop-normalization-20261009/wk-confirmation.json`: totals.denominator=20965
- `u-loop-normalization-20261009/wk-confirmation.json`: totals.measured=20965
- `u-loop-normalization-20261009/wk-confirmation.json`: totals.compiled=13893
- `u-loop-normalization-20261009/summary.json`: targeted_stock_kvm.after.own_body_verdict=admitted
- `u-loop-normalization-20261009.tar.gz:artifact-counts`: regular_files=2
- `u-loop-normalization-20261009.tar.gz:artifact-counts`: member_bytes=1710844

The extract contains 1,438 observation/field/table rows from 3 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 2 regular files and read 3 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-loop-normalization-20261009.tar.gz.001.csv](u-loop-normalization-20261009.tar.gz.001.csv).
