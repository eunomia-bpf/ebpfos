# px3-barrier-scratch-20261010-02

Recorded 2026-10-10 from `results/px3-barrier-scratch-20261010-02`. Run date 2026-10-10 (name); workstream PX3; stored allocation 159,744 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/performance/barrier-scratch-contention/README.md](../../../experiments/proto/archive/performance/barrier-scratch-contention/README.md):

> First run admitted but stopped before timing: guessed `component.data` differed from libbpf's `componen.data`. ELF-section `.data` lookup repaired setup; existing lesson. Failed raw retained; successful compressed raw includes sources/build, native/BPF/JIT disassembly/bytes, consoles, verifier/kernel archives, samples/summary.

Recorded command/input/tool observations:

- `px3-barrier-scratch-20261010-02/build.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `px3-barrier-scratch-20261010-02/bpf/linux-console.log.gz`: Booting from ROM...[    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `px3-barrier-scratch-20261010-02/native/linux-console.log.gz`: Booting from ROM...[    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px3-barrier-scratch-20261010-02/build.log.gz`: 0000000000000328:  R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-barrier-scratch-20261010-02/build.log.gz`: 00000000000008ed:  R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-barrier-scratch-20261010-02/build.log.gz`: 0000000000000000 <_binary__workspaces_repository_results_px3_barrier_scratch_20261010_02_build_xtho7k6y_jit_bin_start>:
- `px3-barrier-scratch-20261010-02/native/jit-disassembly.log.gz`: 5d: e9 52 44 1c c2               	jmp	0xffffffffc21c44b4 <_binary__workspaces_repository_results_px3_barrier_scratch_20261010_02_build_xtho7k6y_jit_bin_end+0xffffffffc21c4452>
- `px3-barrier-scratch-20261010-02:artifact-counts`: regular_files=18
- `px3-barrier-scratch-20261010-02:artifact-counts`: member_bytes=99580

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 18 regular files and read 15 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [px3-barrier-scratch-20261010-02.001.csv](px3-barrier-scratch-20261010-02.001.csv).
