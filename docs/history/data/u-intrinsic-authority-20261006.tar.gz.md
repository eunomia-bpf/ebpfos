# u-intrinsic-authority-20261006.tar.gz

Recorded 2026-10-10 from `results/u-intrinsic-authority-20261006.tar.gz`. Run date 2026-10-06 (name); lane U; stored allocation 593,920 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/u-imports/PURE-VALUE-IMPORTS.md](../../../experiments/u-imports/PURE-VALUE-IMPORTS.md):

> Raw host commands, proof inventories, authority reports, affected roots,
> identities and regression log: `results/u-intrinsic-authority-20261006.tar.gz`.
> Latest guest evidence: `results/m2-unified-c850-20261006.tar.gz` and
> `results/u-provider-bind-20261006.tar.gz`. Next: R's matching-image before/after
> load and composition, followed by the remaining lifetime/effect contracts.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-intrinsic-authority-20261006/intrinsic-non-sleeping.txt`: __probestub_x86_fpu_xstate_check_failed
- `u-intrinsic-authority-20261006/intrinsic-non-sleeping.txt`: __probestub_bpf_xdp_link_attach_failed
- `u-intrinsic-authority-20261006/bindings.tsv`: rows=43552
- `u-intrinsic-authority-20261006/body-comparison.json`: imported_additions[0].status=unsupported_return
- `u-intrinsic-authority-20261006/body-comparison.json`: imported_additions[0].admitted_roots=0
- `u-intrinsic-authority-20261006/provider-non-sleeping.txt`: __probestub_percpu_alloc_percpu_fail
- `u-intrinsic-authority-20261006/provider-non-sleeping.txt`: platform_probe_fail
- `u-intrinsic-authority-20261006/test-cut.log`: closure, native cut, denied/BTF fallback, targeted export dispatch, recursion: pass

The extract contains 20,780 observation/field/table rows from 8 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 20 regular files and read 16 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- u-intrinsic-authority-20261006/common-set-counts.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [u-intrinsic-authority-20261006.tar.gz.001.csv](u-intrinsic-authority-20261006.tar.gz.001.csv), [u-intrinsic-authority-20261006.tar.gz.002.csv](u-intrinsic-authority-20261006.tar.gz.002.csv), [u-intrinsic-authority-20261006.tar.gz.003.csv](u-intrinsic-authority-20261006.tar.gz.003.csv).
