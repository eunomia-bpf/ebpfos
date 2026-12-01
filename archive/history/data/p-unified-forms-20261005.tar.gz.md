# p-unified-forms-20261005.tar.gz

Recorded 2026-10-10 from `results/p-unified-forms-20261005.tar.gz`. Run date 2026-10-05 (name); workstream P; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/p-loop-native-entries/ITERATORS.md](../../../docs/history/toolchain-before-end-state/p-loop-native-entries/ITERATORS.md):

> Raw KVM: `results/p-loop-iterators-20261005/paired-index/` and
> `steps-regression/`. Native/regression logs:
> `results/p-unified-forms-20261005/iterators-native-final2.log` and
> `steps-native.log`. The initial out-of-line nullable-pointer rejection and
> the nonconverging counter attempt are retained under the same result root.
> The passing pair inlines both original and lifted source calls; it does not
> claim to solve native pointer admission.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-unified-forms-20261005/iterators-native-final.log`: subprocess.CalledProcessError: Command '['/tmp/p-iterators-ga_dqfvd/native']' died with <Signals.SIGILL: 4>.
- `p-unified-forms-20261005/iterators-kvm-paired.log`: raise RuntimeError(f"direct-slot KVM failed: {out}/console.log")
- `p-unified-forms-20261005/iterators-native-final.log`: LOOP_ITERATORS_NATIVE_PASS cases=1000 iterations=63 init=once destroy=once
- `p-unified-forms-20261005/iterators-native-final.log`: LOOP_ITERATORS_NATIVE_PASS cases=1000 iterations=257 init=once destroy=once
- `p-unified-forms-20261005/iterators-native-final.log`: LOOP_ITERATORS_NATIVE_PASS cases=1000 iterations=1024 init=once destroy=once
- `p-unified-forms-20261005/iterators-kvm.log`: RuntimeError: direct-slot KVM failed: /workspaces/repository/results/p-loop-iterators-20261005/console.log
- `p-unified-forms-20261005.tar.gz:artifact-counts`: regular_files=11
- `p-unified-forms-20261005.tar.gz:artifact-counts`: member_bytes=4068

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 11 regular files and read 12 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- p-unified-forms-20261005/backend-opcodes.tsv: 4 rows disagree with the table header
- p-unified-forms-20261005/backend-opcodes.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-unified-forms-20261005.tar.gz.001.csv](p-unified-forms-20261005.tar.gz.001.csv).
