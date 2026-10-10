# v-invalid-bounds-four8192-20261003.tar.gz

Recorded 2026-10-10 from `results/v-invalid-bounds-four8192-20261003.tar.gz`. Run date 2026-10-03 (name); lane V; stored allocation 3,284,992 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> For four bounded-map first failures, an 8192-byte diagnostic root was tested
> on the same frozen image and IR in a four-function KVM batch at
> `results/v-invalid-bounds-four8192-20261003/`. All four compiled and **none
> verified**. `mod_node_page_state` advanced to a scalar-versus-per-CPU-pointer
> error; `pcpu_block_update_hint_alloc` and both interval-tree insertions still
> had map range failures. This confirms that changing this map's size is not
> a general invalid-access fix. The measured admission change is **zero**.

Recorded command/input/tool observations:

- `v-invalid-bounds-four8192-20261003/guests/0/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026

Observed results (source statements, including failed attempts):

- `v-invalid-bounds-four8192-20261003/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `v-invalid-bounds-four8192-20261003/guests/0/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `v-invalid-bounds-four8192-20261003/whole-forms.tsv`: counts.kind.module_asm=15527
- `v-invalid-bounds-four8192-20261003/whole-forms.tsv`: counts.kind.asm=32516
- `v-invalid-bounds-four8192-20261003/whole-forms.tsv`: counts.kind.intrinsic=4613
- `v-invalid-bounds-four8192-20261003/machine-table.tsv`: counts.call_kind.call=563
- `v-invalid-bounds-four8192-20261003/machine-table.tsv`: counts.call_kind.callbr=11
- `v-invalid-bounds-four8192-20261003/machine-table.tsv`: counts.call_kind.module=384

The extract contains 13,238 observation/field/table rows from 10 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 61 regular files and read 33 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- v-invalid-bounds-four8192-20261003/audit/counts.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [v-invalid-bounds-four8192-20261003.tar.gz.001.csv](v-invalid-bounds-four8192-20261003.tar.gz.001.csv), [v-invalid-bounds-four8192-20261003.tar.gz.002.csv](v-invalid-bounds-four8192-20261003.tar.gz.002.csv).
