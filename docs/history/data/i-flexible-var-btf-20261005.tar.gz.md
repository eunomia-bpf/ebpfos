# i-flexible-var-btf-20261005.tar.gz

Recorded 2026-10-10 from `results/i-flexible-var-btf-20261005.tar.gz`. Run date 2026-10-05 (name); lane I; stored allocation 172,032 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/i-indirect-metadata/GLOBAL-VAR-BTF.md](../../../docs/history/toolchain-before-end-state/i-indirect-metadata/GLOBAL-VAR-BTF.md):

> Raw commands, identities, exact allocation inventories, regression logs and
> stock guest console are archived in
> **`results/i-flexible-var-btf-20261005.tar.gz`**. The experimental encoder,
> detached BTF and completed guest are retired; only the production encoder,
> small plugin cache and host fixtures remain. The original 44 missing-native-
> address compiler failures remain cleared (`native_identity_summary` for the
> active R image: 5,232 resolved / 69 renamed / zero unavailable).

Recorded command/input/tool observations:

- `i-flexible-var-btf-20261005/commands.txt`: scripts/build-pahole-globals.sh
- `i-flexible-var-btf-20261005/commands.txt`: clang -Wall -Wextra -Werror -I kernel/tools/lib experiments/i-indirect/global-var-btf.c -L .build/libbpf-syscall-probe/build -lbpf -Wl,-rpath,/workspaces/repository/.build/libbpf-syscall-probe/build -o .build/i-native-btf/global-var-btf
- `i-flexible-var-btf-20261005/commands.txt`: python3 experiments/i-indirect/test_flexible_var_btf.py --pahole .build/pahole-globals/build/pahole --probe .build/i-native-btf/global-var-btf --work .build/i-native-btf/flexible-test --globals-plugin .build/i-native-btf/route-plugin/route_globals.so

Observed results (source statements, including failed attempts):

- `i-flexible-var-btf-20261005/import-control.log`: LLVM ERROR: native_global_btf_storage_mismatch: extended
- `i-flexible-var-btf-20261005/kernel-encoder.log`: Ignoring variable '__TRACE_SYSTEM____GFP_RETRY_MAYFAIL_BIT': DWARF has no matching ELF storage
- `i-flexible-var-btf-20261005/fixture-layout.tsv`: rows=3
- `i-flexible-var-btf-20261005/import-control.log`: 0.	Program arguments: opt -load-pass-plugin=.build/r-6dff-route/compiler/route_globals.so -passes=ebpfos-native-globals,verify /workspaces/repository/.build/i-native-btf/flexible-test/source.bc -o /workspaces/repository/.build/i-native-btf/flexible-test/control.bc
- `i-flexible-var-btf-20261005/r-native-layout.tsv`: rows=9454
- `i-flexible-var-btf-20261005.tar.gz:artifact-counts`: regular_files=30
- `i-flexible-var-btf-20261005.tar.gz:artifact-counts`: member_bytes=919532

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 30 regular files and read 30 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- i-flexible-var-btf-20261005/r-native-inventory.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [i-flexible-var-btf-20261005.tar.gz.001.csv](i-flexible-var-btf-20261005.tar.gz.001.csv).
