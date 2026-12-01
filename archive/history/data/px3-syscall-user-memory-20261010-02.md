# px3-syscall-user-memory-20261010-02

Recorded 2026-10-10 from `results/px3-syscall-user-memory-20261010-02`. Run date 2026-10-10 (name); workstream PX3; stored allocation 36,864 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/native-abi/syscall-user-memory/README.md](../../../experiments/proto/archive/native-abi/syscall-user-memory/README.md):

> Passing compressed console/verifier/compiler/disassembly logs and summary;
> initial options-initializer warning;
> completed cases with printk-corrupted serial archive.
> Runner suppresses console chatter/checks archive integrity. Image read in place;
> no canonical IR/BTF/image copy; scratch removed/raw compressed; no whole-image batch.
> Full record and command.
> Prefix lesson;
> residency lesson.
> Preservation audit.

Recorded command/input/tool observations:

- `px3-syscall-user-memory-20261010-02/linux-console.log.gz`: Booting from ROM...[    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `px3-syscall-user-memory-20261010-02/build.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `px3-syscall-user-memory-20261010-02/linux-console.log.gz`: libbpf: prog 'component': BPF program load failed: -EACCES
- `px3-syscall-user-memory-20261010-02/linux-console.log.gz`: libbpf: prog 'component': failed to load: -EACCES
- `px3-syscall-user-memory-20261010-02/linux-console.log.gz`: [    0.523293] busybox (77) used greatest stack depth: 13800 bytes left
- `px3-syscall-user-memory-20261010-02/linux-console.log.gz`: PX3_USER_ADMISSION name=faulting accepted=1 error=0
- `px3-syscall-user-memory-20261010-02/linux-console.log.gz`: PX3_USER_ADMISSION name=nofault accepted=1 error=0
- `px3-syscall-user-memory-20261010-02/summary.json`: failures=0
- `px3-syscall-user-memory-20261010-02:artifact-counts`: regular_files=7
- `px3-syscall-user-memory-20261010-02:artifact-counts`: member_bytes=16418

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 7 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [px3-syscall-user-memory-20261010-02.001.csv](px3-syscall-user-memory-20261010-02.001.csv).
