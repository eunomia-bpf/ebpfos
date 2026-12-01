# r-unified-5ed-20261005.tar.gz

Recorded 2026-10-10 from `results/r-unified-5ed-20261005.tar.gz`. Run date 2026-10-05 (name); workstream R; stored allocation 6,946,816 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md):

> M2 independently re-reads build + full stock console + composed console:
> first stages load 409 (216 native permission), resolve 308 (297 extern
> variables, 11 mismatches), codegen 141, entry 65, link 45, extract 11,
> lower two, workload one. The 45 link losses include one post-emission libbpf
> call relocation; it retains compiler emission credit. Hubs remain
> __static_call_return five, asm_load_gs_index three, copy_mc_enhanced_fast_string
> two. Raw M2 report: results/m2-repin-a306-20261005/r-5ed-composed/report/;
> original R evidence: results/r-unified-5ed-20261005/{guest.log,composed/}.

Recorded command/input/tool observations:

- `r-unified-5ed-20261005/4346-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/r-5ed-route/unified/functions/4346/10.bc -o /workspaces/repository/.build/r-5ed-route/unified/objects/4346.o
- `r-unified-5ed-20261005/13011-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/r-5ed-route/unified/functions/13011/10.bc -o /workspaces/repository/.build/r-5ed-route/unified/objects/13011.o
- `r-unified-5ed-20261005/4532-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/r-5ed-route/unified/functions/4532/10.bc -o /workspaces/repository/.build/r-5ed-route/unified/objects/4532.o

Observed results (source statements, including failed attempts):

- `r-unified-5ed-20261005/4346-codegen.log`: LLVM ERROR: unimplemented opcode: 22
- `r-unified-5ed-20261005/13011-codegen.log`: error: couldn't allocate output register for constraint '{cx}' at line 5089020
- `r-unified-5ed-20261005/4346-codegen.log`: 1.	Running pass 'Function Pass Manager' on module '/workspaces/repository/.build/r-5ed-route/unified/functions/4346/10.bc'.
- `r-unified-5ed-20261005/4346-codegen.log`: 2.	Running pass 'BPF DAG->DAG Pattern Instruction Selection' on function '@kick_process'
- `r-unified-5ed-20261005/12098-program-entry.json`: vm_stat_account.typed_entry=ebpfos_function_entry
- `r-unified-5ed-20261005.tar.gz:artifact-counts`: regular_files=30774
- `r-unified-5ed-20261005.tar.gz:artifact-counts`: member_bytes=32472243

The extract contains 89,102 observation/field/table rows from 1740 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 30,774 regular files and read 16,265 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [r-unified-5ed-20261005.tar.gz.001.csv](r-unified-5ed-20261005.tar.gz.001.csv), [r-unified-5ed-20261005.tar.gz.002.csv](r-unified-5ed-20261005.tar.gz.002.csv), [r-unified-5ed-20261005.tar.gz.003.csv](r-unified-5ed-20261005.tar.gz.003.csv), [r-unified-5ed-20261005.tar.gz.004.csv](r-unified-5ed-20261005.tar.gz.004.csv), [r-unified-5ed-20261005.tar.gz.005.csv](r-unified-5ed-20261005.tar.gz.005.csv), [r-unified-5ed-20261005.tar.gz.006.csv](r-unified-5ed-20261005.tar.gz.006.csv), [r-unified-5ed-20261005.tar.gz.007.csv](r-unified-5ed-20261005.tar.gz.007.csv), [r-unified-5ed-20261005.tar.gz.008.csv](r-unified-5ed-20261005.tar.gz.008.csv), [r-unified-5ed-20261005.tar.gz.009.csv](r-unified-5ed-20261005.tar.gz.009.csv).
