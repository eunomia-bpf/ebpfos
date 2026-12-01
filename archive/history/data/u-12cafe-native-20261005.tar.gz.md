# u-12cafe-native-20261005.tar.gz

Recorded 2026-10-10 from `results/u-12cafe-native-20261005.tar.gz`. Run date 2026-10-05 (name); workstream U; stored allocation 3,190,784 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md):

> **Matching-source unified result:** on the frozen 12cafe 1,004-root cohort,
> the generated table matched the built image's BTF on the first comparison
> (27 entries). The four-vCPU KVM round built **145**, admitted and substituted
> **22**, and ran **18** clean functions: 6,177 compiled calls, 17 fallbacks,
> identical workload output and no divergence. Native permission is the first
> barrier for **3**, and typed container offset for **21**. The dominant first
> barrier is now **824 unavailable native imports at extraction**; those roots
> never reach a verifier load. The three remaining permission names are
> `bpf_ebpfos_effect_tsc` (two roots) and `vdso_fault` (one). Raw full round:
> `results/u-12cafe-native-20261005/`.

Recorded command/input/tool observations:

- `u-12cafe-native-20261005/12411-9.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/u-12cafe-native/compiler/machine.so -passes=function(instcombine,dce),u-prune-unused-externs,verify /workspaces/repository/.build/u-12cafe-native/unified/functions/12411/8.bc -o /workspaces/repository/.build/u-12cafe-native/unified/functions/12411/9.bc
- `u-12cafe-native-20261005/13013-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/u-12cafe-native/unified/functions/13013/10.bc -o /workspaces/repository/.build/u-12cafe-native/unified/objects/13013.o
- `u-12cafe-native-20261005/13438-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/u-12cafe-native/compiler/route_publish.so -passes=ebpfos-route-publish-entry,verify /workspaces/repository/.build/u-12cafe-native/unified/functions/13438/entry.bc -o /workspaces/repository/.build/u-12cafe-native/unified/functions/13438/entry-0.bc

Observed results (source statements, including failed attempts):

- `u-12cafe-native-20261005/12411-9.log`: LLVM ERROR: Instruction Combining did not reach a fixpoint after 1 iterations
- `u-12cafe-native-20261005/13013-codegen.log`: error: couldn't allocate output register for constraint '{cx}' at line 5089020
- `u-12cafe-native-20261005/11699-entry.json`: pcpu_block_refresh_hint.error=native_btf_function_count_0
- `u-12cafe-native-20261005/12100-entry.json`: vm_stat_account.arguments[0]=ptr
- `u-12cafe-native-20261005/12100-entry.json`: vm_stat_account.arguments[1]=i64
- `u-12cafe-native-20261005/whole-0.log`: indirect_candidates	input_pass_values	3619	74	type
- `u-12cafe-native-20261005.tar.gz:artifact-counts`: regular_files=5718
- `u-12cafe-native-20261005.tar.gz:artifact-counts`: member_bytes=27894774

The extract contains 48,818 observation/field/table rows from 362 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 5,718 regular files and read 3,046 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-12cafe-native-20261005.tar.gz.001.csv](u-12cafe-native-20261005.tar.gz.001.csv), [u-12cafe-native-20261005.tar.gz.002.csv](u-12cafe-native-20261005.tar.gz.002.csv), [u-12cafe-native-20261005.tar.gz.003.csv](u-12cafe-native-20261005.tar.gz.003.csv), [u-12cafe-native-20261005.tar.gz.004.csv](u-12cafe-native-20261005.tar.gz.004.csv), [u-12cafe-native-20261005.tar.gz.005.csv](u-12cafe-native-20261005.tar.gz.005.csv), [u-12cafe-native-20261005.tar.gz.006.csv](u-12cafe-native-20261005.tar.gz.006.csv).
