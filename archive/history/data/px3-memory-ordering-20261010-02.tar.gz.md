# px3-memory-ordering-20261010-02.tar.gz

Recorded 2026-10-10 from `results/px3-memory-ordering-20261010-02.tar.gz`. Run date 2026-10-10 (name); workstream PX3; stored allocation 20,480 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/native-abi/memory-ordering/README.md](../../../experiments/proto/archive/native-abi/memory-ordering/README.md):

> Raw: `results/px3-memory-ordering-20261010-02/` (`summary.json`,
> `bpf-disassembly.log.gz`, `fence-compiler.log.gz`, `build.log.gz`, separate
> `native/` and `bpf/` compressed consoles and full verifier logs).
> Original wake-only setup retained in `-01/`. Image read in place:
> `.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`, Linux
> `7.1.8-00269-gb809cfaaf37b-dirty`, GCC 13.3, build #63, 2026-10-03.
> No canonical input/image copied and no whole-image batch executed.

Recorded command/input/tool observations:

- `px3-memory-ordering-20261010-02/bpf/linux-console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `px3-memory-ordering-20261010-02/build.log.gz`: 0.	Program arguments: clang-18 -O2 -target bpf -mcpu=v3 -c /workspaces/repository/experiments/proto/archive/native-abi/memory-ordering/fence-control.c -o /workspaces/repository/results/px3-memory-ordering-20261010-02/build-7725ir4o/fence.o
- `px3-memory-ordering-20261010-02/build.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `px3-memory-ordering-20261010-02/build.log.gz`: fatal error: error in backend: Cannot select: 0x5a8f8be0db00: ch = AtomicFence 0x5a8f8bdc8930, TargetConstant:i64<7>, TargetConstant:i64<1>
- `px3-memory-ordering-20261010-02/build.log.gz`: clang-18: error: clang frontend command failed with exit code 70 (use -v to see invocation)
- `px3-memory-ordering-20261010-02/bpf/linux-console.log.gz`: [    0.617503] busybox (76) used greatest stack depth: 13808 bytes left
- `px3-memory-ordering-20261010-02/bpf/linux-console.log.gz`: [    0.635187] busybox (77) used greatest stack depth: 13656 bytes left
- `px3-memory-ordering-20261010-02/bpf/linux-console.log.gz`: [    1.853442] control (78) used greatest stack depth: 12936 bytes left
- `px3-memory-ordering-20261010-02/native/linux-summary.txt`: PX3_EXIT=0
- `px3-memory-ordering-20261010-02.tar.gz:artifact-counts`: regular_files=13
- `px3-memory-ordering-20261010-02.tar.gz:artifact-counts`: member_bytes=22736

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 13 regular files and read 12 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [px3-memory-ordering-20261010-02.tar.gz.001.csv](px3-memory-ordering-20261010-02.tar.gz.001.csv).
