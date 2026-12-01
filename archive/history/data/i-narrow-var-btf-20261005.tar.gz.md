# i-narrow-var-btf-20261005.tar.gz

Recorded 2026-10-10 from `results/i-narrow-var-btf-20261005.tar.gz`. Run date 2026-10-05 (name); workstream I; stored allocation 5,083,136 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/i-indirect-metadata/GLOBAL-VAR-BTF.md](../../../docs/history/toolchain-before-end-state/i-indirect-metadata/GLOBAL-VAR-BTF.md):

> Raw tools, source-layout API diagnostic, native/IR semantics, failed replay
> constraint, regression logs and stock guest console:
> **`results/i-narrow-var-btf-20261005.tar.gz`**. Own completed host and guest
> outputs are retired after archival. This metadata step's measured movement
> is **compiled +0 / admitted +0 / composed +0 / clean running +0**; latest
> completed unified counts are **751 / 19 / 19 / 16**.

Recorded command/input/tool observations:

- `i-narrow-var-btf-20261005/commands.txt`: scripts/build-native-var-debug.sh
- `i-narrow-var-btf-20261005/commands.txt`: python3 experiments/i-indirect/test_narrow_var_btf.py --native-plugin .build/native-var-debug/native_var_debug.so --globals-plugin .build/i-native-btf/route-plugin/route_globals.so --pahole .build/pahole-globals/build/pahole --probe .build/i-native-btf/global-var-btf --work .build/i-native-btf/narrow-test
- `i-narrow-var-btf-20261005/commands.txt`: python3 experiments/i-indirect/test_native_var_debug.py --plugin .build/native-var-debug/native_var_debug.so --pahole scripts/pahole-globals.sh --probe .build/i-native-btf/global-var-btf

Observed results (source statements, including failed attempts):

- `i-narrow-var-btf-20261005/replay-unavailable.log`: FileNotFoundError: [Errno 2] No such file or directory: '/workspaces/repository/.build/r-6dff-route/native/kernel-build/.vmlinux.o.cmd'
- `i-narrow-var-btf-20261005/unified/canonical-cohort.tsv`: counts.first_failure.=994
- `i-narrow-var-btf-20261005/bpf-import-layout.tsv`: rows=2
- `i-narrow-var-btf-20261005/control-btf-layout.tsv`: rows=0
- `i-narrow-var-btf-20261005/debug-btf-layout.tsv`: rows=2
- `i-narrow-var-btf-20261005/unified/stock-loads.tsv`: outcomes[748].failure=native_kfunc_permission
- `i-narrow-var-btf-20261005/unified/stock-loads.tsv`: outcomes[749].failure=other_verifier_or_interleaved
- `i-narrow-var-btf-20261005/unified/stock-loads.tsv`: outcomes[750].failure=other_verifier_or_interleaved

The extract contains 37,575 observation/field/table rows from 19 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 61 regular files and read 57 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [i-narrow-var-btf-20261005.tar.gz.001.csv](i-narrow-var-btf-20261005.tar.gz.001.csv), [i-narrow-var-btf-20261005.tar.gz.002.csv](i-narrow-var-btf-20261005.tar.gz.002.csv), [i-narrow-var-btf-20261005.tar.gz.003.csv](i-narrow-var-btf-20261005.tar.gz.003.csv), [i-narrow-var-btf-20261005.tar.gz.004.csv](i-narrow-var-btf-20261005.tar.gz.004.csv).
