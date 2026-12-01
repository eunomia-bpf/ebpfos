# p-call-abi-kvm-20261002.tar.gz

Recorded 2026-10-10 from `results/p-call-abi-kvm-20261002.tar.gz`. Run date 2026-10-02 (name); workstream P; stored allocation 6,565,888 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/retired-archive/experiments/p-planner/call-abi-frontier/kvm.md](../../../docs/history/retired-archive/experiments/p-planner/call-abi-frontier/kvm.md):

> ```sh
> opt -load-pass-plugin=<plugin.so> -passes=p-call-abi-pack,verify -S \
>   archive/experiments/p-planner/call-abi-frontier/probe.ll -o <packed.ll>
> llc -mtriple=bpf -mcpu=v3 -filetype=obj <packed.ll> -o <probe.o>
> sh archive/experiments/p-planner/call-abi-frontier/run-kvm.sh \
>   <results-directory> <kernel-bzImage> <probe.o>
> ```
>
> Raw baseline/compiler logs, transformed IR, object, image hashes, initramfs,
> and serial console: `results/p-call-abi-kvm-20261002/`.

Recorded command/input/tool observations:

- `p-call-abi-kvm-20261002/kvm/guest.log`: [    0.000000] Linux version 7.1.8-00193-g72237ebe70b9-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #65 SMP PREEMPT_DYNAMIC Thu Oct  1 23:04:35 UTC 2026

Observed results (source statements, including failed attempts):

- `p-call-abi-kvm-20261002/baseline.log`: error: <unknown>:0:0: in function sum7 i64 (ptr, i64, i64, i64, i64, i64, i64): stack arguments are not supported
- `p-call-abi-kvm-20261002/baseline.log`: error: <unknown>:0:0: in function entry i32 (ptr): 0x589433d90cd0: i64 = GlobalAddress<ptr @sum7> 0 too many arguments
- `p-call-abi-kvm-20261002/kvm/qemu-exit-code.txt`: 1
- `p-call-abi-kvm-20261002/kvm/guest.log`: [    1.469337] i2c i2c-0: Memory type 0x07 not supported yet, not instantiating SPD
- `p-call-abi-kvm-20261002/kvm/guest.log`: [    1.875459] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `p-call-abi-kvm-20261002.tar.gz:artifact-counts`: regular_files=22
- `p-call-abi-kvm-20261002.tar.gz:artifact-counts`: member_bytes=10140903
- `p-call-abi-kvm-20261002.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=3

The extract contains 20 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 22 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-call-abi-kvm-20261002.tar.gz.001.csv](p-call-abi-kvm-20261002.tar.gz.001.csv).
