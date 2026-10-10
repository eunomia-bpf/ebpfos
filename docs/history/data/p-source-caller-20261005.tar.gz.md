# p-source-caller-20261005.tar.gz

Recorded 2026-10-10 from `results/p-source-caller-20261005.tar.gz`. Run date 2026-10-05 (name); lane P; stored allocation 13,750,272 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/p-source-caller/README.md](../../../docs/history/toolchain-before-end-state/p-source-caller/README.md):

> The paired matching-source **d93da09c4**, LLVM **18.1.3**, C++ recipe
> **bf607796** cut cohort has **1,028 executed functions**. Full compilation and
> matching-image stock KVM reload remain **147 compiled / 12 admitted**:
> **compiled +0, admitted +0**. Composed/exercised counts are **unmeasured**;
> the load diagnostic installs zero bindings and does not establish composed
> execution. The caller-PC roots stop earlier at extraction in this cut. Of
> 147 objects, 146 are byte-identical; the other has identical disassembled
> instructions/relocations. The full reload tests its metadata too.
>
> Raw: `results/p-source-caller-20261005/current/{cohort,load}/`,
> `current/comparison.json`. The paired matching-source baseline is M2's
> `results/m2-fresh-d93-bf607-20261005/`.
>
> M2 has since pinned **6566d5b6e**, a **1,020-function** cohort still lacking
> a fresh matching-source round. Its latest completed c58/I composed result is
> **10/1,016**, 637 compiled calls, zero fallbacks; that run predates this change
> and is not a measured effect of it. See `experiments/m2-busybox-set/STATUS.md`
> and `results/m2-repin-6566-20261005/i-composed/report/`. Old objects are not
> composed across descriptor-ID drift.

Recorded command/input/tool observations:

- `p-source-caller-20261005/final-overlay/4504-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/p-source-caller/final-overlay/functions/4504/9.bc -o /workspaces/repository/.build/p-source-caller/final-overlay/objects/4504.o
- `p-source-caller-20261005/current/cohort/13011-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/p-source-caller/current/functions/13011/10.bc -o /workspaces/repository/.build/p-source-caller/current/objects/13011.o
- `p-source-caller-20261005/current/cohort/1344-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/p-source-caller/current/functions/1344/10.bc -o /workspaces/repository/.build/p-source-caller/current/objects/1344.o

Observed results (source statements, including failed attempts):

- `p-source-caller-20261005/final-overlay/10772-codegen.log`: error: kernel-src/mm/util.c:140:3: in function uprobe_copy_process void (ptr, i64, ptr): A call to built-in function 'memcpy' is not supported.
- `p-source-caller-20261005/final-overlay/12611-codegen.log`: error: kernel-src/include/trace/events/kmem.h:57:1: in function __kvmalloc_node_noprof void (i64, i64, i32, i32, ptr): 0x60e4a3b93780: i64 = GlobalAddress<ptr @__do_trace_kmalloc> 0, kernel-src/include/trace/events/kmem.h:57:1 @[ kernel-src/mm/slub.c:5272:2 @[ kernel-src/mm/slub.c:6807:8 ] ] too many arguments
- `p-source-caller-20261005/final-overlay/12611-codegen.log`: error: kernel-src/include/trace/events/kmem.h:57:1: in function __kvmalloc_node_noprof void (i64, i64, i32, i32, ptr): 0x60e4a3b93390: i64 = GlobalAddress<ptr @__do_trace_kmalloc> 0, kernel-src/include/trace/events/kmem.h:57:1 @[ kernel-src/mm/slub.c:5260:3 @[ kernel-src/mm/slub.c:6807:8 ] ] too many arguments
- `p-source-caller-20261005/cohort/13073-5.log.gz`: indirect_target	__SCT__x86_pmu_put_event_constraints	__probestub_x86_fpu_xstate_check_failed	native_import
- `p-source-caller-20261005/cohort/13073-5.log.gz`: indirect_target	__SCT__x86_pmu_put_event_constraints	perf_trace_bpf_xdp_link_attach_failed	native_import
- `p-source-caller-20261005/cohort/13073-5.log.gz`: indirect_target	__SCT__x86_pmu_put_event_constraints	trace_event_raw_event_bpf_xdp_link_attach_failed	native_import

The extract contains 91,657 observation/field/table rows from 2193 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 37,486 regular files and read 19,837 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- p-source-caller-20261005/final-overlay/koperation-data/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-source-caller-20261005/final-overlay/koperation-data/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-source-caller-20261005/current/cohort/koperation-data/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-source-caller-20261005/current/cohort/koperation-data/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-source-caller-20261005/cohort/koperation-data/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-source-caller-20261005/cohort/koperation-data/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [p-source-caller-20261005.tar.gz.001.csv](p-source-caller-20261005.tar.gz.001.csv), [p-source-caller-20261005.tar.gz.002.csv](p-source-caller-20261005.tar.gz.002.csv), [p-source-caller-20261005.tar.gz.003.csv](p-source-caller-20261005.tar.gz.003.csv), [p-source-caller-20261005.tar.gz.004.csv](p-source-caller-20261005.tar.gz.004.csv), [p-source-caller-20261005.tar.gz.005.csv](p-source-caller-20261005.tar.gz.005.csv), [p-source-caller-20261005.tar.gz.006.csv](p-source-caller-20261005.tar.gz.006.csv), [p-source-caller-20261005.tar.gz.007.csv](p-source-caller-20261005.tar.gz.007.csv), [p-source-caller-20261005.tar.gz.008.csv](p-source-caller-20261005.tar.gz.008.csv), [p-source-caller-20261005.tar.gz.009.csv](p-source-caller-20261005.tar.gz.009.csv), [p-source-caller-20261005.tar.gz.010.csv](p-source-caller-20261005.tar.gz.010.csv), [p-source-caller-20261005.tar.gz.011.csv](p-source-caller-20261005.tar.gz.011.csv), [p-source-caller-20261005.tar.gz.012.csv](p-source-caller-20261005.tar.gz.012.csv), [p-source-caller-20261005.tar.gz.013.csv](p-source-caller-20261005.tar.gz.013.csv).
