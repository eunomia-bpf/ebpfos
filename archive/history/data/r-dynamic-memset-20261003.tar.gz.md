# r-dynamic-memset-20261003.tar.gz

Recorded 2026-10-10 from `results/r-dynamic-memset-20261003.tar.gz`. Run date 2026-10-03 (name); workstream R; stored allocation 94,208 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/dual-pointer-current.md](../../../docs/history/runtime-before-end-state/dual-pointer-current.md):

> All 77 retries emitted BPF and were loaded in two real four-vCPU KVM guests;
> both reached `F_GUEST_END` (40 and 37 cases). `can_vma_merge_right` was the
> only new admission. The other 922 rows and earlier admissions were retained
> from `results/r-dynamic-memset-20261003/coverage.tsv`, yielding the combined
> 999-row table. The image SHA-256 is
> `65dcb7cd92d23fc92fd259ba1cb888f390c5dded187fde2adc1e973afc388d80`.
> Compiler: Ubuntu LLVM 18.1.3. The stock kernel verifier and its limits were
> unchanged. A separate one-function KVM run through the runner's new `dual`
> mode admitted the same function; its object SHA-256 matched the cohort object
> (`5319b7e159dd0e581846631efcfab6441443a50ec7b3d452541493cd7d815eb4`).

Recorded command/input/tool observations:

- `r-dynamic-memset-20261003/control-guest.log.gz`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026
- `r-dynamic-memset-20261003/candidate/work/12526/codegen-memset.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/r-memset/pilot/candidate/work/12526/memset.bc -o /workspaces/repository/.build/r-memset/pilot/candidate/objects/12526.o
- `r-dynamic-memset-20261003/candidate/work/12526/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/r-memset/pilot/candidate/work/12526/irq.bc -o /workspaces/repository/.build/r-memset/pilot/candidate/objects/12526.o

Observed results (source statements, including failed attempts):

- `r-dynamic-memset-20261003/control-coverage.tsv`: counts.first_failure.builtin_memcpy=5
- `r-dynamic-memset-20261003/control-coverage.tsv`: counts.first_failure.=1
- `r-dynamic-memset-20261003/control-coverage.tsv`: rows=6
- `r-dynamic-memset-20261003/control/work/14062/codegen-asm.log`: error: /workspaces/repository/kernel/fs/d_path.c:51:3: in function prepend i1 (ptr, ptr, i32): A call to built-in function 'memset' is not supported.
- `r-dynamic-memset-20261003.tar.gz:artifact-counts`: regular_files=186
- `r-dynamic-memset-20261003.tar.gz:artifact-counts`: member_bytes=600032

The extract contains 40,611 observation/field/table rows from 6 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 186 regular files and read 185 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [r-dynamic-memset-20261003.tar.gz.001.csv](r-dynamic-memset-20261003.tar.gz.001.csv), [r-dynamic-memset-20261003.tar.gz.002.csv](r-dynamic-memset-20261003.tar.gz.002.csv), [r-dynamic-memset-20261003.tar.gz.003.csv](r-dynamic-memset-20261003.tar.gz.003.csv), [r-dynamic-memset-20261003.tar.gz.004.csv](r-dynamic-memset-20261003.tar.gz.004.csv).
