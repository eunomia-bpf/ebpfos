# lk-typed-export-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-typed-export-20261005.tar.gz`. Run date 2026-10-05 (name); workstream LK; stored allocation 4,665,344 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/README.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/README.md):

> Kernel `26081f95a` supports the linker's BTF-marked namespaced typed exports.
> For publication refusal controls, compile `typed-export-refusal.bpf.c` with
> Clang `-target bpf -mcpu=v3 -O2 -g` once for each of `LK_BAD_AMBIGUOUS`,
> `LK_BAD_WIDTH`, `LK_BAD_PARAMETER`, `LK_BAD_STATIC`, `LK_BAD_ROOT`, naming
> the objects `ambiguous.o`, `width.o`, `parameter.o`, `static.o`, `root.o`.
> Build `native-context-run.c` with `-DLK_TYPED_EXPORT_REFUSALS` as `refusal-run`
> in that same directory. Set `LK_TYPED_EXPORT_CONTROLS` to the directory when
> running the recipe above; it stock-loads all five and requires EPROTOTYPE
> publication refusals before executing the real P provider. Source-provider
> and refusal-control counts remain distinct. The #17 diagnostic image and
> objects are recorded in `results/lk-typed-export-20261005.tar.gz`.

Recorded command/input/tool observations:

- `lk-typed-export-20261005/kvm-controls-fixed-root/console.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #17 SMP PREEMPT Mon Oct  5 13:34:26 UTC 2026
- `lk-typed-export-20261005/kvm-controls-fixed-root/compiler.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `lk-typed-export-20261005/native-context-final/commands.log`: COMMAND clang -O1 -g -emit-llvm -c /workspaces/repository/.build/lk-component-linker/native-context/host/source.c -o /workspaces/repository/.build/lk-component-linker/native-context/host/source.bc

Observed results (source statements, including failed attempts):

- `lk-typed-export-20261005/kvm-controls-fixed-root/console.log`: libbpf: prog 'root': BPF program load failed: -EBUSY
- `lk-typed-export-20261005/kvm-controls-fixed-root/console.log`: libbpf: prog 'root': failed to load: -EBUSY
- `lk-typed-export-20261005/object-plan-final.json`: summary.per_function_admitted=0
- `lk-typed-export-20261005/public.tsv`: rows=3
- `lk-typed-export-20261005/public.tsv`: counts.kind.function=2
- `lk-typed-export-20261005/planner/private-copy-plan.json`: components[0].per_function_admitted=1
- `lk-typed-export-20261005/planner/private-copy-plan.json`: summary.per_function_admitted=2
- `lk-typed-export-20261005/object-plan.log`: LLVM ERROR: missing BTF type 24

The extract contains 1,488 observation/field/table rows from 40 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 127 regular files and read 107 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [lk-typed-export-20261005.tar.gz.001.csv](lk-typed-export-20261005.tar.gz.001.csv).
