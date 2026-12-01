# v-aborted-union-scalar-design-switch-20261006.tar.gz

Recorded 2026-10-10 from `results/v-aborted-union-scalar-design-switch-20261006.tar.gz`. Run date 2026-10-06 (name); workstream V; stored allocation 77,824 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> The abandoned pre-phase draft diagnostics are separately archived in
> `results/v-aborted-union-scalar-design-switch-20261006.tar.gz`; no cohort
> rebuild or guest from that draft is claimed. No removed Python generator is
> restored or called. Completed owned transient cuts/guest files are reclaimed
> and one owned kernel build variant is kept for reuse.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-union-scalar-reads-6531-20261006/recorded-build.tsv`: counts.reason.error: invalid operand in inline asm: 'shrl $$12,${0:k}=4
- `v-union-scalar-reads-6531-20261006/recorded-build.tsv`: counts.reason.<inline asm>:1:2: error: invalid register/token name=28
- `v-union-scalar-reads-6531-20261006/ABORTED.json`: reason=Maintainer design-before-rollout phase supersedes broad error-message retry
- `v-union-scalar-reads-6531-20261006/candidate-config.json`: whole_steps[0].passes=ebpfos-indirect-candidates,ebpfos-module-asm-return,verify
- `v-union-scalar-reads-6531-20261006/candidate-config.json`: pre_entry_steps[0].passes=ebpfos-btf-types,verify
- `v-union-scalar-reads-6531-20261006/union-scalar-tests.log`: 1 error generated.
- `v-aborted-union-scalar-design-switch-20261006.tar.gz:artifact-counts`: regular_files=18
- `v-aborted-union-scalar-design-switch-20261006.tar.gz:artifact-counts`: member_bytes=269569

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 18 regular files and read 10 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- v-union-scalar-reads-6531-20261006/native-noreturn-flags.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-aborted-union-scalar-design-switch-20261006.tar.gz.001.csv](v-aborted-union-scalar-design-switch-20261006.tar.gz.001.csv).
