# lk-cpp-export-owners-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-cpp-export-owners-20261005.tar.gz`. Run date 2026-10-05 (name); workstream LK; stored allocation 770,048 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> Recorded repro, manifest/IR controls, actual U cut + I counted-native separation,
> binary image and selected-package controls pass. Current M3 plan is entirely
> equal to its recorded result: 1,605 candidates, 5,238 bindings, 5,670 refused,
> 19,133 native candidates, 1,272 dependency groups. M3 currently exports every
> member, so no cohort delta is claimed. Raw
> `results/lk-cpp-export-owners-20261005/`. No new KVM loads/admissions/costs or
> unified R running-count gain; latest retained scalar fixture is 2 active/6 total
> loads, 3 admitted/executed global members, duplication 4/3, TSC body-inclusive
> 2.77/18.75/18.48 ns native/owned/borrowed, BusyBox composed zero. No removed
> generator restored or called. R's canonical direct-entry guest and general
> L1 contract-call emission/publication remain open.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `lk-cpp-export-owners-20261005/cut.log`: libbpf: failed to find BTF for extern 'foo' [5] section: -2
- `lk-cpp-export-owners-20261005/before.log`: AssertionError: [{'candidates': ['b', 'private-copy'], 'importer': 'a', 'reason': 'ambiguous_export_owner', 'symbol': 'foo'}, {'candidates': ['b', 'private-copy'], 'importer': 'c', 'reason': 'ambiguous_export_owner', 'symbol': 'foo'}]
- `lk-cpp-export-owners-20261005/image.log`: LK_CPP_IMAGE_HOST_PASS binary BTF match, stale prototype/interface/shared layout and bool encoding refusals, IDs ignored
- `lk-cpp-export-owners-20261005/before/private-copy-plan.json`: components[0].per_function_admitted=1
- `lk-cpp-export-owners-20261005/before/private-copy-plan.json`: refused_bindings[0].reason=ambiguous_export_owner
- `lk-cpp-export-owners-20261005/recorded-manifest-plan.json.gz`: replacement_importers.struct:ucounts[4]=struct:sigqueue
- `lk-cpp-export-owners-20261005/recorded-manifest-plan.json.gz`: replacement_importers.struct:ucounts[5]=struct:task_struct
- `lk-cpp-export-owners-20261005/recorded-manifest-plan.json.gz`: summary.per_function_admitted=0

The extract contains 5,735 observation/field/table rows from 6 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 16 regular files and read 13 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [lk-cpp-export-owners-20261005.tar.gz.001.csv](lk-cpp-export-owners-20261005.tar.gz.001.csv).
