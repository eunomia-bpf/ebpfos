# r-native-object-route-20261005.tar.gz

Recorded 2026-10-10 from `results/r-native-object-route-20261005.tar.gz`. Run date 2026-10-05 (name); workstream R; stored allocation 1,581,056 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/UNIFIED.md](../../../docs/history/runtime-before-end-state/UNIFIED.md):

> At that compiler-only checkpoint, accepted, loaded, running, compiled-call
> and fallback counts were unmeasured. The preceding diagnostic
> redirection KVM measurement remains **31 composed / 29 exercised / 792 compiled
> calls / zero fallbacks**, identical BusyBox output:
> `results/r-native-object-route-20261005.tar.gz` (`final/console.log`). Those historical
> counts and the retired probe census are not unified acceptance results.

Recorded command/input/tool observations:

- `r-native-object-route-20261005/matching-all/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #16 SMP PREEMPT Mon Oct  5 01:27:10 UTC 2026
- `r-native-object-route-20261005/all/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #16 SMP PREEMPT Mon Oct  5 01:27:10 UTC 2026
- `r-native-object-route-20261005/compiler.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `r-native-object-route-20261005/test.log`: PASS: live object identity/fields, PHI/GEP lowering, invalid bindings rejected
- `r-native-object-route-20261005/callback-build.tsv`: counts.status.failed=1
- `r-native-object-route-20261005/extraction-test.log`: PASS: callbacks survive a route cut; whole-LTO temporary removed
- `r-native-object-route-20261005/callback-build.tsv`: rows=40
- `r-native-object-route-20261005/matching-addresses.tsv`: rows=33315
- `r-native-object-route-20261005.tar.gz:artifact-counts`: regular_files=32
- `r-native-object-route-20261005.tar.gz:artifact-counts`: member_bytes=8171613

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 32 regular files and read 22 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- r-native-object-route-20261005/matching-addresses.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [r-native-object-route-20261005.tar.gz.001.csv](r-native-object-route-20261005.tar.gz.001.csv).
