# kfifo-source-pointer-final-20261001.tar.gz

Recorded 2026-10-10 from `results/kfifo-source-pointer-final-20261001.tar.gz`. Run date 2026-10-01 (name); workstream KFIFO; stored allocation 1,294,336 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/kfifo-source-closure-pointer.md](../../../docs/history/toolchain-before-end-state/kfifo-source-closure-pointer.md):

> In `results/kfifo-source-pointer-final-20261001/`, Clang 18.1.3 failed to
> compile the experiment entry at the arena-to-generic pointer cast. Clang
> 19.1.1 compiled and linked it. The four-vCPU KVM verifier then rejected the
> program with `R6 invalid mem access 'scalar'`: the unchanged method read the
> `data` pointer field from an arena object, but its generated BPF did not
> retain that field's arena pointer type. The raw Clang 18 failure, linked BPF
> object, complete verifier log, image hash, and tool identities are in the
> result. The method did **not** execute.

Recorded command/input/tool observations:

- `kfifo-source-pointer-final-20261001/build.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `kfifo-source-pointer-final-20261001/build.txt`: Ubuntu clang version 19.1.1 (1ubuntu1~24.04.2)
- `kfifo-source-pointer-final-20261001/clang18-compiler.log`: 0.	Program arguments: clang-18 -target bpf -O2 -g -Wall -Wextra -Werror -c /workspaces/repository/experiments/kfifo-source-closure/pointer_probe.bpf.c -o /workspaces/repository/results/kfifo-source-pointer-final-20261001/pointer-clang18.bpf.o

Observed results (source statements, including failed attempts):

- `kfifo-source-pointer-final-20261001/clang18-compiler.log`: fatal error: error in backend: Cannot select: 0x57b9dd1f1920: i64 = addrspacecast[1 -> 0] 0x57b9dd1f1d10, experiments/kfifo-source-closure/pointer_probe.bpf.c:74:18
- `kfifo-source-pointer-final-20261001/clang18-compiler.log`: clang-18: error: clang frontend command failed with exit code 70 (use -v to see invocation)
- `kfifo-source-pointer-final-20261001/summary.txt`: KFIFO_POINTER_LOAD_REJECT errno=13
- `kfifo-source-pointer-final-20261001/summary.txt`: qemu_status=1
- `kfifo-source-pointer-final-20261001/console.log`: R6 invalid mem access 'scalar'
- `kfifo-source-pointer-final-20261001.tar.gz:artifact-counts`: member_bytes=5777152
- `kfifo-source-pointer-final-20261001.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=5
- `kfifo-source-pointer-final-20261001.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=1

The extract contains 151 observation/field/table rows from 2 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 44 regular files and read 29 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [kfifo-source-pointer-final-20261001.tar.gz.001.csv](kfifo-source-pointer-final-20261001.tar.gz.001.csv).
