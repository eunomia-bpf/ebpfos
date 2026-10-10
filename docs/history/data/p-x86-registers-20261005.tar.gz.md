# p-x86-registers-20261005.tar.gz

Recorded 2026-10-10 from `results/p-x86-registers-20261005.tar.gz`. Run date 2026-10-05 (name); lane P; stored allocation 13,492,224 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-planner-rounds.md](../../../docs/history/2026-10-10-p-planner-rounds.md):

> Nine native fixtures compare the original inline asm against lifted IR on
> 100,000 random inputs each: **900,000 comparisons pass**. The four new
> fixtures compare the tied return and adjacent memory as well as the stored
> value, across 32/64-bit register and immediate stores. Existing ordinary
> memory-store fixtures pass. LLVM verification and direct BPF emission pass.
> Untied outputs, distinct memory bindings, incompatible memory widths,
> unsupported instruction streams, LOCK MOV and section-bearing calls remain
> untouched. Both the current source and the exact frozen cohort plugin pass.
>
> Raw evidence: `results/p-x86-registers-20261005/`, including
> `native-move.log`, `native-frozen.log` and frozen compiler inputs. No kernel
> change, deleted Python generator or ELF repair is involved.
>
> <a id="x86-tied-move-cohort"></a>
> ## Cohort

Recorded command/input/tool observations:

- `p-x86-registers-20261005/cohort/4346-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/p-x86-registers/unified/functions/4346/9.bc -o /workspaces/repository/.build/p-x86-registers/unified/objects/4346.o
- `p-x86-registers-20261005/cohort/4532-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/p-x86-registers/unified/functions/4532/9.bc -o /workspaces/repository/.build/p-x86-registers/unified/objects/4532.o
- `p-x86-registers-20261005/cohort/3425-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/p-x86-registers/unified/functions/3425/9.bc -o /workspaces/repository/.build/p-x86-registers/unified/objects/3425.o

Observed results (source statements, including failed attempts):

- `p-x86-registers-20261005/baseline-build.tsv`: counts.reason.error: invalid operand in inline asm: 'shrl $$12,${0:k}=4
- `p-x86-registers-20261005/baseline-build.tsv`: counts.reason.error: kernel-src/fs/dcache.c:1839:2: in function __d_alloc void (ptr, ptr, ptr): A call to built-in function 'memcpy' is not supported.=1
- `p-x86-registers-20261005/13030.tsv`: rows=6
- `p-x86-registers-20261005/13030.tsv`: counts.kind.asm=6
- `p-x86-registers-20261005/13030.tsv`: counts.call_kind.call=6
- `p-x86-registers-20261005/748.tsv`: counts.call_kind.callbr=1
- `p-x86-registers-20261005.tar.gz:artifact-counts`: regular_files=31362
- `p-x86-registers-20261005.tar.gz:artifact-counts`: member_bytes=116016668

The extract contains 92,242 observation/field/table rows from 1888 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 31,362 regular files and read 16,657 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- p-x86-registers-20261005/mc-names.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-x86-registers-20261005/source-returnaddr.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-x86-registers-20261005/mc-number.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-x86-registers-20261005.tar.gz.001.csv](p-x86-registers-20261005.tar.gz.001.csv), [p-x86-registers-20261005.tar.gz.002.csv](p-x86-registers-20261005.tar.gz.002.csv), [p-x86-registers-20261005.tar.gz.003.csv](p-x86-registers-20261005.tar.gz.003.csv), [p-x86-registers-20261005.tar.gz.004.csv](p-x86-registers-20261005.tar.gz.004.csv), [p-x86-registers-20261005.tar.gz.005.csv](p-x86-registers-20261005.tar.gz.005.csv), [p-x86-registers-20261005.tar.gz.006.csv](p-x86-registers-20261005.tar.gz.006.csv), [p-x86-registers-20261005.tar.gz.007.csv](p-x86-registers-20261005.tar.gz.007.csv), [p-x86-registers-20261005.tar.gz.008.csv](p-x86-registers-20261005.tar.gz.008.csv), [p-x86-registers-20261005.tar.gz.009.csv](p-x86-registers-20261005.tar.gz.009.csv), [p-x86-registers-20261005.tar.gz.010.csv](p-x86-registers-20261005.tar.gz.010.csv), [p-x86-registers-20261005.tar.gz.011.csv](p-x86-registers-20261005.tar.gz.011.csv), [p-x86-registers-20261005.tar.gz.012.csv](p-x86-registers-20261005.tar.gz.012.csv).
