# p-set8-membership-20261002.tar.gz

Recorded 2026-10-10 from `results/p-set8-membership-20261002.tar.gz`. Run date 2026-10-02 (name); workstream P; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/retired-archive/experiments/p-planner/import-callable/same-image-set8.md](../../../docs/history/retired-archive/experiments/p-planner/import-callable/same-image-set8.md):

> This same-image result narrows the earlier KVM finding: the guest used a
> different image and denied all seven direct kfunc calls, while the planner
> image's static built-in set8 data also has no matching provider entry.
> Absence from these static vmlinux sets does not prove that a module cannot
> register a kfunc later, nor does BTF membership alone establish valid
> arguments, ownership, lifetime, or admission in a program type. The
> component contract and cut are unchanged. This audit did not boot a guest.
>
> Raw per-provider and control tables, tool output and input hashes are under
> `results/p-set8-membership-20261002/`. Reproduce:
>
> ```sh
> python3 tools/componentizer/plan/btf_set8_membership.py \
>   --image results/p-planner-20261001/build/vmlinux \
>   --imports archive/experiments/p-planner/import-btf-checks.tsv \
>   --out results/p-set8-membership-20261002/provider-set8.tsv
> ```

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-set8-membership-20261002/provider-set8.tsv`: rows=7
- `p-set8-membership-20261002/control-btf.tsv`: rows=1
- `p-set8-membership-20261002/control-btf.tsv`: counts.status.abi_shape=1
- `p-set8-membership-20261002/control-set8.tsv`: rows=1
- `p-set8-membership-20261002.tar.gz:artifact-counts`: regular_files=5
- `p-set8-membership-20261002.tar.gz:artifact-counts`: member_bytes=725

The extract contains 95 observation/field/table rows from 4 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 5 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-set8-membership-20261002.tar.gz.001.csv](p-set8-membership-20261002.tar.gz.001.csv).
