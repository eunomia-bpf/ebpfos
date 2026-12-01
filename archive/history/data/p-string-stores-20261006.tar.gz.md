# p-string-stores-20261006.tar.gz

Recorded 2026-10-10 from `results/p-string-stores-20261006.tar.gz`. Run date 2026-10-06 (name); workstream P; stored allocation 210,567,168 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-planner-rounds.md](../../../docs/history/2026-10-10-p-planner-rounds.md):

> Raw: `results/p-string-stores-20261006.tar.gz`, including stock and composed
> transcripts, per-root build/load tables, final objects, compiler configuration,
> native differential logs, and failed intermediate candidates. Control:
> `results/r-unified-6531-20261006.tar.gz`. Large source IR and kernel images
> remain in the canonical input location, not results.

Recorded command/input/tool observations:

- `p-string-stores-20261006/10879-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/p-x86-active/cohort/frozen/route_publish.so -passes=ebpfos-route-publish-entry,verify .build/p-x86-active/cohort/functions/10879/entry.bc -o .build/p-x86-active/cohort/functions/10879/entry-0.bc
- `p-string-stores-20261006/11397-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj .build/p-x86-active/cohort/functions/11397/12.bc -o .build/p-x86-active/cohort/objects/11397.o
- `p-string-stores-20261006/11401-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj .build/p-x86-active/cohort/functions/11401/12.bc -o .build/p-x86-active/cohort/objects/11401.o

Observed results (source statements, including failed attempts):

- `p-string-stores-20261006/10538-codegen.log`: <inline asm>:1:2: error: invalid register/token name
- `p-string-stores-20261006/10664-codegen.log`: error: kernel-src/kernel/events/core.c:14775:16: in function inherit_event void (ptr, ptr, ptr, ptr, ptr): 0x6391064ff9d0: i64 = GlobalAddress<ptr @perf_event_alloc> 0, kernel-src/kernel/events/core.c:14775:16 too many arguments
- `p-string-stores-20261006/1070-codegen.log`: error: kernel-src/arch/x86/kernel/sys_x86_64.c:89:9: in function __x64_sys_mmap void (ptr, ptr): 0x5c4b81e95490: i64 = GlobalAddress<ptr @ksys_mmap_pgoff> 0, kernel-src/arch/x86/kernel/sys_x86_64.c:89:9 @[ kernel-src/arch/x86/kernel/sys_x86_64.c:82:1 @[ kernel-src/arch/x86/kernel/sys_x86_64.c:82:1 ] ] too many arguments
- `p-string-stores-20261006/summary.json`: failures.lower=4
- `p-string-stores-20261006.tar.gz:artifact-counts`: regular_files=35766
- `p-string-stores-20261006.tar.gz:artifact-counts`: member_bytes=245802055

The extract contains 96,991 observation/field/table rows from 1831 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 35,766 regular files and read 18,804 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-string-stores-20261006.tar.gz.001.csv](p-string-stores-20261006.tar.gz.001.csv), [p-string-stores-20261006.tar.gz.002.csv](p-string-stores-20261006.tar.gz.002.csv), [p-string-stores-20261006.tar.gz.003.csv](p-string-stores-20261006.tar.gz.003.csv), [p-string-stores-20261006.tar.gz.004.csv](p-string-stores-20261006.tar.gz.004.csv), [p-string-stores-20261006.tar.gz.005.csv](p-string-stores-20261006.tar.gz.005.csv), [p-string-stores-20261006.tar.gz.006.csv](p-string-stores-20261006.tar.gz.006.csv), [p-string-stores-20261006.tar.gz.007.csv](p-string-stores-20261006.tar.gz.007.csv), [p-string-stores-20261006.tar.gz.008.csv](p-string-stores-20261006.tar.gz.008.csv), [p-string-stores-20261006.tar.gz.009.csv](p-string-stores-20261006.tar.gz.009.csv), [p-string-stores-20261006.tar.gz.010.csv](p-string-stores-20261006.tar.gz.010.csv), [p-string-stores-20261006.tar.gz.011.csv](p-string-stores-20261006.tar.gz.011.csv), [p-string-stores-20261006.tar.gz.012.csv](p-string-stores-20261006.tar.gz.012.csv), [p-string-stores-20261006.tar.gz.013.csv](p-string-stores-20261006.tar.gz.013.csv), [p-string-stores-20261006.tar.gz.014.csv](p-string-stores-20261006.tar.gz.014.csv).
