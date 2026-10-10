# q-kop-pointer-ids-20261005.tar.gz

Recorded 2026-10-10 from `results/q-kop-pointer-ids-20261005.tar.gz`. Run date 2026-10-05 (name); lane Q; stored allocation 3,031,040 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-planner-kop-pointer-tags-rounds.md](../../../docs/history/2026-10-10-p-planner-kop-pointer-tags-rounds.md):

> Raw code/data, BTF tests, discovery comparisons, fresh matching-cohort
> inventories and guest output: `results/q-kop-pointer-ids-20261005/`.
> The temporary image, VM filesystem and initramfs were removed after the run;
> paired raw TSVs compressed.

Recorded command/input/tool observations:

- `q-kop-pointer-ids-20261005/kvm/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Mon Oct  5 01:16:38 UTC 2026

Observed results (source statements, including failed attempts):

- `q-kop-pointer-ids-20261005/current-canonical/before/frontier/executed-frontier.tsv`: counts.baseline_failure.=1015
- `q-kop-pointer-ids-20261005/current-canonical/after/frontier/executed-frontier.tsv`: counts.baseline_failure.=1015
- `q-kop-pointer-ids-20261005/current-canonical/data/opcode-manifest.tsv`: rows=21
- `q-kop-pointer-ids-20261005/current-canonical/data/intrinsic-opcodes.tsv`: rows=4665
- `q-kop-pointer-ids-20261005/current-canonical/data/intrinsic-opcodes.tsv`: counts.mc_opcode.MOV64rr=4665
- `q-kop-pointer-ids-20261005/canonical-ids.tsv`: rows=24
- `q-kop-pointer-ids-20261005/README.md`: Initial void-type reader failure and old-IR/new-cohort report mismatch retained.
- `q-kop-pointer-ids-20261005/before-development-ids.tsv`: rows=28

The extract contains 22,972 observation/field/table rows from 30 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 110 regular files and read 67 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- q-kop-pointer-ids-20261005/current-canonical/data/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- q-kop-pointer-ids-20261005/current-canonical/data/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- q-kop-pointer-ids-20261005/current-canonical/after-forms.tsv.gz: decompressed text exceeds 2000000 bytes bytes of text not read
- q-kop-pointer-ids-20261005/current-canonical/before-forms.tsv.gz: decompressed text exceeds 2000000 bytes bytes of text not read
- q-kop-pointer-ids-20261005/data/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- q-kop-pointer-ids-20261005/data/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- q-kop-pointer-ids-20261005/bootstrap-development-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- q-kop-pointer-ids-20261005/after-forms.tsv.gz: decompressed text exceeds 2000000 bytes bytes of text not read

14 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [q-kop-pointer-ids-20261005.tar.gz.001.csv](q-kop-pointer-ids-20261005.tar.gz.001.csv), [q-kop-pointer-ids-20261005.tar.gz.002.csv](q-kop-pointer-ids-20261005.tar.gz.002.csv), [q-kop-pointer-ids-20261005.tar.gz.003.csv](q-kop-pointer-ids-20261005.tar.gz.003.csv), [q-kop-pointer-ids-20261005.tar.gz.004.csv](q-kop-pointer-ids-20261005.tar.gz.004.csv).
