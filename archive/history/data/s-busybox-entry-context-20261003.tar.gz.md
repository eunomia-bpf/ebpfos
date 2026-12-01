# s-busybox-entry-context-20261003.tar.gz

Recorded 2026-10-10 from `results/s-busybox-entry-context-20261003.tar.gz`. Run date 2026-10-03 (name); workstream S; stored allocation 174,317,568 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md):

> The selection is exactly the 990 names traced during the BusyBox workload in
> `results/u-busybox-ipi-20261003/trace-final/executed-functions.tsv`.
> The trace, compilation IR and all load guests use image SHA-256
> `6660ff9e18aa5198ba5b05c5bcc414f9516faea62114288feeb297a5d66e0697`.
> This is the newer set, not the older 1,021-name trace from another image.
> Compiler: Ubuntu Clang/LLVM 18.1.3. Guest: Linux 7.1.8, real KVM,
> `-enable-kvm -cpu host -smp 4`, stock verifier and its upstream budget.
>
> Raw evidence is `results/s-busybox-entry-context-20261003/`:
>
> - `control-full/coverage.tsv` and `candidate-full/coverage.tsv` contain all
>   990 selected roots; corresponding `guests/{0,1}/guest.log` record every
>   object load. All four guests report four CPUs, `F_GUEST_END`, and QEMU
>   exit 0. The same function times out during verification in both arms;
>   it is counted as neither an admission nor a rejection.
> - Both arms reuse the unchanged 726 preflight stops from
>   `results/p-current-20261003/full/`, regenerate all 264 roots that clear
>   that preflight, and freshly load all 156 emitted BPF objects. F/P/U,
>   machine imports, ABI packing, pruning, form table, maps (4096 bytes ×16),
>   bound imports and splitter are frozen at compiler revision
>   `52567490fc0a3ced30b41c3ada0b14d8d753f21e`. Only the candidate root and
>   context plugins differ.
> - `paired.py`, `root-{control,candidate}.cpp`, `context-candidate.cpp`,
>   `koperation-ids.tsv`, and per-function logs retain the exact experiment
>   recipe and sources. Replays use `python3
>   results/s-busybox-entry-context-20261003/paired.py control-repeat [context excerpt ends]

Recorded command/input/tool observations:

- `s-busybox-entry-context-20261003/candidate-full/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Sat Oct  3 04:29:07 UTC 2026
- `s-busybox-entry-context-20261003/candidate-full/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Sat Oct  3 04:29:07 UTC 2026
- `s-busybox-entry-context-20261003/candidate-full/work/10604/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/s-busybox-entry-context-20261003/candidate-full/work/10604/abi.bc -o /workspaces/repository/results/s-busybox-entry-context-20261003/candidate-full/objects/10604.o

Observed results (source statements, including failed attempts):

- `s-busybox-entry-context-20261003/candidate-full/coverage.tsv`: counts.first_failure.unmapped_x86_operation=726
- `s-busybox-entry-context-20261003/candidate-full/coverage.tsv`: counts.first_failure.unresolved_external_btf=5
- `s-busybox-entry-context-20261003/candidate-full/coverage.tsv`: rows=990
- `s-busybox-entry-context-20261003/regression.log`: PASS: consuming/producing/nested context; balanced, unequal paths, loops and callbacks unchanged; all source bodies preserved
- `s-busybox-entry-context-20261003.tar.gz:artifact-counts`: regular_files=8035
- `s-busybox-entry-context-20261003.tar.gz:artifact-counts`: member_bytes=212193002

The extract contains 50,673 observation/field/table rows from 229 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 8,035 regular files and read 7,621 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [s-busybox-entry-context-20261003.tar.gz.001.csv](s-busybox-entry-context-20261003.tar.gz.001.csv), [s-busybox-entry-context-20261003.tar.gz.002.csv](s-busybox-entry-context-20261003.tar.gz.002.csv), [s-busybox-entry-context-20261003.tar.gz.003.csv](s-busybox-entry-context-20261003.tar.gz.003.csv), [s-busybox-entry-context-20261003.tar.gz.004.csv](s-busybox-entry-context-20261003.tar.gz.004.csv), [s-busybox-entry-context-20261003.tar.gz.005.csv](s-busybox-entry-context-20261003.tar.gz.005.csv), [s-busybox-entry-context-20261003.tar.gz.006.csv](s-busybox-entry-context-20261003.tar.gz.006.csv).
