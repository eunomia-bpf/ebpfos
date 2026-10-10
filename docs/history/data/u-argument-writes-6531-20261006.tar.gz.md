# u-argument-writes-6531-20261006.tar.gz

Recorded 2026-10-10 from `results/u-argument-writes-6531-20261006.tar.gz`. Run date 2026-10-06 (name); lane U; stored allocation 20,221,952 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/ARGUMENT-WRITES-6531.md](../../../docs/history/toolchain-before-end-state/ARGUMENT-WRITES-6531.md):

> Host regressions cover accepted scalar/void mutators and rejected pointer
> stores, escaped pointers, unknown calls, recursion, atomics, volatile stores,
> dynamic offsets, BTF bounds and overlapping pointer fields. The runtime
> suite passes nine tests with two skips using the frozen entry plugin.
> An initial build attempted the removed `KF_TRUSTED_ARGS` flag and failed
> before execution; it is retained as a diagnostic trial, not a guest result.
> A shared ABI dictionary was later overwritten by the newer e8e round. This
> partial build was stopped and its objects discarded. The final build uses a
> private dictionary emitted from 6531 BTF by the frozen C++ ABI pass. The
> completed extraction is reused; all final objects are rebuilt.
>
> Raw evidence: `results/u-argument-writes-6531-20261006.tar.gz`. Large IR and
> images stay under `.build`; unused earlier cut archives were removed.

Recorded command/input/tool observations:

- `u-argument-writes-6531-20261006/trial-shared-abi/12673-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/r-current-compiler/route_publish.so -passes=ebpfos-route-publish-entry,verify /workspaces/repository/.build/u-effect-active/argument-writes/unified/functions/12673/entry.bc -o /workspaces/repository/.build/u-effect-active/argument-writes/unified/functions/12673/entry-0.bc
- `u-argument-writes-6531-20261006/trial-shared-abi/12672-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/r-current-compiler/route_publish.so -passes=ebpfos-route-publish-entry,verify /workspaces/repository/.build/u-effect-active/argument-writes/unified/functions/12672/entry.bc -o /workspaces/repository/.build/u-effect-active/argument-writes/unified/functions/12672/entry-0.bc
- `u-argument-writes-6531-20261006/trial-shared-abi/12669-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/r-current-compiler/route_publish.so -passes=ebpfos-route-publish-entry,verify /workspaces/repository/.build/u-effect-active/argument-writes/unified/functions/12669/entry.bc -o /workspaces/repository/.build/u-effect-active/argument-writes/unified/functions/12669/entry-0.bc

Observed results (source statements, including failed attempts):

- `u-argument-writes-6531-20261006/runtime-test.log`: ERROR: test_codegen_failure_removes_partial_object (__main__.PipelineTest.test_codegen_failure_removes_partial_object)
- `u-argument-writes-6531-20261006/runtime-test.log`: File "/workspaces/repository/runtime/test_unified.py", line 71, in test_codegen_failure_removes_partial_object
- `u-argument-writes-6531-20261006/argument-writes-final.tsv`: rows=830
- `u-argument-writes-6531-20261006/argument-writes-final.tsv`: numeric.bytes.count=830
- `u-argument-writes-6531-20261006/readonly.txt`: __probestub_mm_vmscan_kswapd_reclaim_fail
- `u-argument-writes-6531-20261006/readonly.txt`: __probestub_percpu_alloc_percpu_fail
- `u-argument-writes-6531-20261006/readonly.txt`: platform_probe_fail

The extract contains 163,581 observation/field/table rows from 2188 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 41,758 regular files and read 21,982 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- u-argument-writes-6531-20261006/trial-shared-abi/koperation-data/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-argument-writes-6531-20261006/trial-shared-abi/koperation-data/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-argument-writes-6531-20261006/round/koperation-data/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-argument-writes-6531-20261006/round/koperation-data/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [u-argument-writes-6531-20261006.tar.gz.001.csv](u-argument-writes-6531-20261006.tar.gz.001.csv), [u-argument-writes-6531-20261006.tar.gz.002.csv](u-argument-writes-6531-20261006.tar.gz.002.csv), [u-argument-writes-6531-20261006.tar.gz.003.csv](u-argument-writes-6531-20261006.tar.gz.003.csv), [u-argument-writes-6531-20261006.tar.gz.004.csv](u-argument-writes-6531-20261006.tar.gz.004.csv), [u-argument-writes-6531-20261006.tar.gz.005.csv](u-argument-writes-6531-20261006.tar.gz.005.csv), [u-argument-writes-6531-20261006.tar.gz.006.csv](u-argument-writes-6531-20261006.tar.gz.006.csv), [u-argument-writes-6531-20261006.tar.gz.007.csv](u-argument-writes-6531-20261006.tar.gz.007.csv), [u-argument-writes-6531-20261006.tar.gz.008.csv](u-argument-writes-6531-20261006.tar.gz.008.csv), [u-argument-writes-6531-20261006.tar.gz.009.csv](u-argument-writes-6531-20261006.tar.gz.009.csv), [u-argument-writes-6531-20261006.tar.gz.010.csv](u-argument-writes-6531-20261006.tar.gz.010.csv), [u-argument-writes-6531-20261006.tar.gz.011.csv](u-argument-writes-6531-20261006.tar.gz.011.csv), [u-argument-writes-6531-20261006.tar.gz.012.csv](u-argument-writes-6531-20261006.tar.gz.012.csv), [u-argument-writes-6531-20261006.tar.gz.013.csv](u-argument-writes-6531-20261006.tar.gz.013.csv), [u-argument-writes-6531-20261006.tar.gz.014.csv](u-argument-writes-6531-20261006.tar.gz.014.csv), [u-argument-writes-6531-20261006.tar.gz.015.csv](u-argument-writes-6531-20261006.tar.gz.015.csv), [u-argument-writes-6531-20261006.tar.gz.016.csv](u-argument-writes-6531-20261006.tar.gz.016.csv), [u-argument-writes-6531-20261006.tar.gz.017.csv](u-argument-writes-6531-20261006.tar.gz.017.csv), [u-argument-writes-6531-20261006.tar.gz.018.csv](u-argument-writes-6531-20261006.tar.gz.018.csv), [u-argument-writes-6531-20261006.tar.gz.019.csv](u-argument-writes-6531-20261006.tar.gz.019.csv), [u-argument-writes-6531-20261006.tar.gz.020.csv](u-argument-writes-6531-20261006.tar.gz.020.csv), [u-argument-writes-6531-20261006.tar.gz.021.csv](u-argument-writes-6531-20261006.tar.gz.021.csv), [u-argument-writes-6531-20261006.tar.gz.022.csv](u-argument-writes-6531-20261006.tar.gz.022.csv), [u-argument-writes-6531-20261006.tar.gz.023.csv](u-argument-writes-6531-20261006.tar.gz.023.csv).
