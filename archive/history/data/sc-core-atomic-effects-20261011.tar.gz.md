# sc-core-atomic-effects-20261011.tar.gz

Recorded 2026-10-10 from `results/sc-core-atomic-effects-20261011.tar.gz`. Run date 2026-10-11 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/SELECTED-AREA-EFFECTS-20261011.md](../../archive/experiments/sc-static-calls/SELECTED-AREA-EFFECTS-20261011.md):

> APIC and clock remain open: the partial query leaves **21,433** source bodies
> unread. The first overlay control failed because its declaration did not
> dominate the tested write; the corrected control and encoded-address controls
> pass. An existing control then caught absent-kind registration; the reader
> now enumerates existing tags to keep discovery read-only. WK pruned its
> prepared IR before that metadata-only repair could repeat the actual-body pair;
> the earlier pair is retained. The final canonical six-body query matches
> its baseline exactly. Key CSV. Raw frozen compilers,
> paired queries, commands and failed/passing controls:
> `results/sc-core-atomic-effects-20261011/`, compressed after publication to
> `results/sc-core-atomic-effects-20261011.tar.gz`. Canonical inputs are referenced
> in place. WK's next full admission/closure delta and separate native/eBPF
> differential remain pending.

Recorded command/input/tool observations:

- `sc-core-atomic-effects-20261011/commands.txt`: Working directory /workspaces/repository unless specified; all canonical and WK input paths are in inputs.json.
- `sc-core-atomic-effects-20261011/commands.txt`: Only the six functions in functions.txt are materialized. No whole-image round/batch or KVM launched.
- `sc-core-atomic-effects-20261011/commands.txt`: Source snapshots: tracked tools/componentizer paths plus kernel/tools/lib/bpf headers; baseline unchanged, final applies indirect_calls.h repair and test_object_types.cpp controls.

Observed results (source statements, including failed attempts):

- `sc-core-atomic-effects-20261011/SHA256-MANIFEST.json`: failed-overlay-control.cpp=5c2344b545a812d198fd42ef1032aae9aebd7c3baa3e8f0b84d597bcc12a7d32
- `sc-core-atomic-effects-20261011/SHA256-MANIFEST.json`: failed-overlay-diagnostic.cpp=c95f0fc199fdb9b49afc9253d527146ef6c7e9b16a9a2d16a05a4bf8048d3759
- `sc-core-atomic-effects-20261011/SHA256-MANIFEST.json`: baseline/tools/componentizer/abi_debug_pass.cpp=e109caa7b3522d3592ec19eb03b1332ca263078767b4ddc9714bdf82d86c6bb7
- `sc-core-atomic-effects-20261011/SHA256-MANIFEST.json`: baseline/tools/componentizer/btf_container_pass.cpp=d89aa991b5f1c92e4594beeeaa658323c4985fefb2f6e11fb7ba966e4006cd26
- `sc-core-atomic-effects-20261011/SHA256-MANIFEST.json`: baseline/tools/componentizer/btf_type_pass.cpp=4a112205c536681c8cda9b20df7301d0635c6a6c2822439cb53910d1eb6be7e5
- `sc-core-atomic-effects-20261011/static-controls.log`: Registration descriptor/object reads retain paired probes and residual writes; all mutable sets stay open: pass
- `sc-core-atomic-effects-20261011/static-controls.log`: Static update uses copied source field effects; unknown writers remain open: pass
- `sc-core-atomic-effects-20261011/static-controls.log`: Nested record/union initializer leaves and nested source stores retained: pass

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 3,487 regular files and read 540 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sc-core-atomic-effects-20261011/baseline/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- sc-core-atomic-effects-20261011/baseline/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- sc-core-atomic-effects-20261011/candidate/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- sc-core-atomic-effects-20261011/candidate/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- sc-core-atomic-effects-20261011/final/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- sc-core-atomic-effects-20261011/final/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- sc-core-atomic-effects-20261011/final3-candidate.json: JSON parsing failed; preserved diagnostic lines only

CSV extracts: [sc-core-atomic-effects-20261011.tar.gz.001.csv](sc-core-atomic-effects-20261011.tar.gz.001.csv), [sc-core-atomic-effects-20261011.tar.gz.002.csv](sc-core-atomic-effects-20261011.tar.gz.002.csv), [sc-core-atomic-effects-20261011.tar.gz.003.csv](sc-core-atomic-effects-20261011.tar.gz.003.csv), [sc-core-atomic-effects-20261011.tar.gz.004.csv](sc-core-atomic-effects-20261011.tar.gz.004.csv), [sc-core-atomic-effects-20261011.tar.gz.005.csv](sc-core-atomic-effects-20261011.tar.gz.005.csv), [sc-core-atomic-effects-20261011.tar.gz.006.csv](sc-core-atomic-effects-20261011.tar.gz.006.csv), [sc-core-atomic-effects-20261011.tar.gz.007.csv](sc-core-atomic-effects-20261011.tar.gz.007.csv), [sc-core-atomic-effects-20261011.tar.gz.008.csv](sc-core-atomic-effects-20261011.tar.gz.008.csv), [sc-core-atomic-effects-20261011.tar.gz.009.csv](sc-core-atomic-effects-20261011.tar.gz.009.csv), [sc-core-atomic-effects-20261011.tar.gz.010.csv](sc-core-atomic-effects-20261011.tar.gz.010.csv), [sc-core-atomic-effects-20261011.tar.gz.011.csv](sc-core-atomic-effects-20261011.tar.gz.011.csv), [sc-core-atomic-effects-20261011.tar.gz.012.csv](sc-core-atomic-effects-20261011.tar.gz.012.csv), [sc-core-atomic-effects-20261011.tar.gz.013.csv](sc-core-atomic-effects-20261011.tar.gz.013.csv), [sc-core-atomic-effects-20261011.tar.gz.014.csv](sc-core-atomic-effects-20261011.tar.gz.014.csv), [sc-core-atomic-effects-20261011.tar.gz.015.csv](sc-core-atomic-effects-20261011.tar.gz.015.csv), [sc-core-atomic-effects-20261011.tar.gz.016.csv](sc-core-atomic-effects-20261011.tar.gz.016.csv), [sc-core-atomic-effects-20261011.tar.gz.017.csv](sc-core-atomic-effects-20261011.tar.gz.017.csv), [sc-core-atomic-effects-20261011.tar.gz.018.csv](sc-core-atomic-effects-20261011.tar.gz.018.csv), [sc-core-atomic-effects-20261011.tar.gz.019.csv](sc-core-atomic-effects-20261011.tar.gz.019.csv), [sc-core-atomic-effects-20261011.tar.gz.020.csv](sc-core-atomic-effects-20261011.tar.gz.020.csv), [sc-core-atomic-effects-20261011.tar.gz.021.csv](sc-core-atomic-effects-20261011.tar.gz.021.csv), [sc-core-atomic-effects-20261011.tar.gz.022.csv](sc-core-atomic-effects-20261011.tar.gz.022.csv), [sc-core-atomic-effects-20261011.tar.gz.023.csv](sc-core-atomic-effects-20261011.tar.gz.023.csv), [sc-core-atomic-effects-20261011.tar.gz.024.csv](sc-core-atomic-effects-20261011.tar.gz.024.csv), [sc-core-atomic-effects-20261011.tar.gz.025.csv](sc-core-atomic-effects-20261011.tar.gz.025.csv), [sc-core-atomic-effects-20261011.tar.gz.026.csv](sc-core-atomic-effects-20261011.tar.gz.026.csv), [sc-core-atomic-effects-20261011.tar.gz.027.csv](sc-core-atomic-effects-20261011.tar.gz.027.csv), [sc-core-atomic-effects-20261011.tar.gz.028.csv](sc-core-atomic-effects-20261011.tar.gz.028.csv), [sc-core-atomic-effects-20261011.tar.gz.029.csv](sc-core-atomic-effects-20261011.tar.gz.029.csv), [sc-core-atomic-effects-20261011.tar.gz.030.csv](sc-core-atomic-effects-20261011.tar.gz.030.csv).
