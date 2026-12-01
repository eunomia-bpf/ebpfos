# lk-cpp-cut-imports-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-cpp-cut-imports-20261005.tar.gz`. Run date 2026-10-05 (name); workstream LK; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> Resolved calls drop native dispatch metadata; pending declarations drop `.ksyms`,
> preventing I/libbpf native rebinding. Native-only imports remain counted. Actual
> U/I/binary-BTF controls, the preceding `5eccefb6` baseline and stock libbpf pending-
> extern open refusal pass. Raw `results/lk-cpp-cut-imports-20261005/`. L1 entry
> emission/publication remain open, not replaced by a native fallback or freplace.
> No KVM/running gain: historical 29 active / 32 cumulative loads, 30 admitted /
> 28 initially composed; 3 global / 11 static linked members, duplication 1.071,
> one scope pair joined / zero admitted, old 50–60 / 960–1,170 ns call-plus-helper.

Recorded command/input/tool observations:

- `lk-cpp-cut-imports-20261005/compiler.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `lk-cpp-cut-imports-20261005/cut-test.log`: libbpf: failed to find BTF for extern 'foo' [5] section: -2
- `lk-cpp-cut-imports-20261005/cut-test.log`: LK_CPP_CUT_IMPORTS_HOST_PASS real native cut, pending component vs counted native, stale contracts/address/ABI and indirect refusals
- `lk-cpp-cut-imports-20261005/packages-test.log`: LK_CPP_PACKAGES_HOST_PASS selected exports, private copies, SCCs, binary ELF/image ABI and status-layout refusals, Python orchestration
- `lk-cpp-cut-imports-20261005/baseline-calls.tsv`: counts.kind.indirect_or_machine=2
- `lk-cpp-cut-imports-20261005/plan-test.log`: LK_CPP_PLAN_HOST_PASS typed bindings, refusals, SCC order, members, counted-native separation
- `lk-cpp-cut-imports-20261005/image-test.log`: LK_CPP_IMAGE_HOST_PASS binary BTF match, stale prototype/interface/shared layout and bool encoding refusals, IDs ignored

The extract contains 26 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 14 regular files and read 10 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [lk-cpp-cut-imports-20261005.tar.gz.001.csv](lk-cpp-cut-imports-20261005.tar.gz.001.csv).
