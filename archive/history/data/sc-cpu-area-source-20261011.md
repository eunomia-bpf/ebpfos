# sc-cpu-area-source-20261011

Recorded 2026-10-10 from `results/sc-cpu-area-source-20261011`. Run date 2026-10-11 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is sc cpu area source 20261011. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `sc-cpu-area-source-20261011/commands.txt`: Frozen compiler pair: git archive 732aec936 tools/componentizer; matching libbpf headers in both trees. Candidate differs in the three SC source paths recorded in comparison.json. No canonical IR, BTF or images copied.
- `sc-cpu-area-source-20261011/commands.txt`: Initial extraction: llvm-extract --func=__mutex_lock --func=__schedule --func=trace_buffer_unlock_commit_regs --func=ktime_get_with_offset --func=handle_mm_fault /workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc -o definitions-stripped.bc
- `sc-cpu-area-source-20261011/commands.txt`: Final extraction: same five functions plus --glob=__preempt_count --glob=trace_buffered_event_cnt --glob=user_stack_count, output core.bc. Actual source definitions, not synthesized initializers.

Observed results (source statements, including failed attempts):

- `sc-cpu-area-source-20261011/indirect-controls.log`: subprocess.CalledProcessError: Command '['/workspaces/repository/results/sc-cpu-area-source-20261011/indirect-controls/object-types', '/workspaces/repository/results/sc-cpu-area-source-20261011/indirect-controls/fixture.bc', '/workspaces/repository/results/sc-cpu-area-source-20261011/indirect-controls/fixture.o']' returned non-zero exit status 1.
- `sc-cpu-area-source-20261011/indirect-final-controls.log`: {"bounded_private_writer_variants":15,"dispatch_lowered":false,"fields":2,"indexed_private_storage_variants":13,"mode":"mismatch","nominal_authority_unchanged":true,"overrun_refused":true,"prototype_refused":true,"raw_observer_refused":false,"targets":1,"unknown_input_refused":true}
- `sc-cpu-area-source-20261011/indirect-controls.log`: MC callback memory effects: scalar and bit-string footprints, per-CPU operands, changed/indexed refusals and existing controls pass
- `sc-cpu-area-source-20261011/indirect-controls.log`: Native fixed-array elements and first flexible-tail element identify containers; bounds and nominal identity remain separate: pass
- `sc-cpu-area-source-20261011/indirect-controls.log`: Descriptor stores retain all 10 bytes: data span excludes callback effects; short, crossing and callback-overlay spans keep writes; source attributes retained: pass
- `sc-cpu-area-source-20261011/candidate/tools/componentizer/migrate/README.md`: match 768 cases per caller, including complete post-states and invalid requests.
- `sc-cpu-area-source-20261011/candidate/tools/componentizer/migrate/README.md`: reverse projections,224 invalid extent/null/overlap requests and80
- `sc-cpu-area-source-20261011/candidate/tools/componentizer/migrate/README.md`: invalid requests with unchanged target. The report independently reconstructs

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 2,494 regular files and read 330 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sc-cpu-area-source-20261011/baseline/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- sc-cpu-area-source-20261011/baseline/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- sc-cpu-area-source-20261011/candidate/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- sc-cpu-area-source-20261011/candidate/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [sc-cpu-area-source-20261011.001.csv](sc-cpu-area-source-20261011.001.csv), [sc-cpu-area-source-20261011.002.csv](sc-cpu-area-source-20261011.002.csv), [sc-cpu-area-source-20261011.003.csv](sc-cpu-area-source-20261011.003.csv), [sc-cpu-area-source-20261011.004.csv](sc-cpu-area-source-20261011.004.csv), [sc-cpu-area-source-20261011.005.csv](sc-cpu-area-source-20261011.005.csv), [sc-cpu-area-source-20261011.006.csv](sc-cpu-area-source-20261011.006.csv), [sc-cpu-area-source-20261011.007.csv](sc-cpu-area-source-20261011.007.csv), [sc-cpu-area-source-20261011.008.csv](sc-cpu-area-source-20261011.008.csv), [sc-cpu-area-source-20261011.009.csv](sc-cpu-area-source-20261011.009.csv), [sc-cpu-area-source-20261011.010.csv](sc-cpu-area-source-20261011.010.csv), [sc-cpu-area-source-20261011.011.csv](sc-cpu-area-source-20261011.011.csv), [sc-cpu-area-source-20261011.012.csv](sc-cpu-area-source-20261011.012.csv), [sc-cpu-area-source-20261011.013.csv](sc-cpu-area-source-20261011.013.csv), [sc-cpu-area-source-20261011.014.csv](sc-cpu-area-source-20261011.014.csv), [sc-cpu-area-source-20261011.015.csv](sc-cpu-area-source-20261011.015.csv), [sc-cpu-area-source-20261011.016.csv](sc-cpu-area-source-20261011.016.csv), [sc-cpu-area-source-20261011.017.csv](sc-cpu-area-source-20261011.017.csv), [sc-cpu-area-source-20261011.018.csv](sc-cpu-area-source-20261011.018.csv).
