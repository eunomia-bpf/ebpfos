# u-busybox-slice-preempt-20261002.tar.gz

Recorded 2026-10-10 from `results/u-busybox-slice-preempt-20261002.tar.gz`. Run date 2026-10-02 (name); workstream U; stored allocation 36,265,984 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/u-imports/BUSYBOX-PREEMPT-PAIR.md](../../archive/experiments/u-imports/BUSYBOX-PREEMPT-PAIR.md):

> The matching image and IR are those in
> `../m2-busybox-set/slice.md`, image SHA-256
> `9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`.
> Clang and LLVM are 18.1.3. The stock verifier ran in a real four-vCPU KVM
> guest. Raw paired runs and guest logs are in
> `results/u-busybox-slice-preempt-20261002/`.

Recorded command/input/tool observations:

- `u-busybox-slice-preempt-20261002/kfunc-probe/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `u-busybox-slice-preempt-20261002/candidate-direct/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `u-busybox-slice-preempt-20261002/candidate-direct/work/12250/arena_abi.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/u-busybox-slice-preempt-20261002/candidate-direct/abi.so -passes=ebpfos-pack-defined-return,ebpfos-pack-defined-abi,ebpfos-arena-abi,verify /workspaces/repository/results/u-busybox-slice-preempt-20261002/candidate-direct/work/12250/linked.bc -o /workspaces/repository/results/u-busybox-slice-preempt-20261002/candidate-direct/work/12250/abi.bc

Observed results (source statements, including failed attempts):

- `u-busybox-slice-preempt-20261002/kfunc-probe/guest.log`: libbpf: prog 'f_probe_entry': BPF program load failed: Invalid argument
- `u-busybox-slice-preempt-20261002/kfunc-probe/guest.log`: libbpf: prog 'f_probe_entry': failed to load: -22
- `u-busybox-slice-preempt-20261002/kfunc-probe/qemu-exit-code.txt`: 0
- `u-busybox-slice-preempt-20261002/kfunc-probe/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `u-busybox-slice-preempt-20261002/kfunc-probe/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `u-busybox-slice-preempt-20261002.tar.gz:artifact-counts`: member_bytes=124614040
- `u-busybox-slice-preempt-20261002.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=10
- `u-busybox-slice-preempt-20261002.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=15

The extract contains 40,326 observation/field/table rows from 44 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 393 regular files and read 272 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-busybox-slice-preempt-20261002.tar.gz.001.csv](u-busybox-slice-preempt-20261002.tar.gz.001.csv), [u-busybox-slice-preempt-20261002.tar.gz.002.csv](u-busybox-slice-preempt-20261002.tar.gz.002.csv), [u-busybox-slice-preempt-20261002.tar.gz.003.csv](u-busybox-slice-preempt-20261002.tar.gz.003.csv), [u-busybox-slice-preempt-20261002.tar.gz.004.csv](u-busybox-slice-preempt-20261002.tar.gz.004.csv), [u-busybox-slice-preempt-20261002.tar.gz.005.csv](u-busybox-slice-preempt-20261002.tar.gz.005.csv).
