# package-generator-20261001.tar.gz

Recorded 2026-10-10 from `results/package-generator-20261001.tar.gz`. Run date 2026-10-01 (name); workstream PACKAGE; stored allocation 409,534,464 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/package/STATUS.md](../../../docs/history/toolchain-before-end-state/package/STATUS.md):

> - `generate.py` resolves planner slots (or source initializers omitted from P's selected cut) against pinned-kernel BTF and route IDs. It emits frame wrappers and method masks; `seal.py` emits the ELF, effect IDs/names, policy and admission record.
> - Real 4-vCPU KVM, stock verifier: `results/package-generator-20261001/{char,dummy}-kvm-fresh/guest.log` and `veth-kvm/guest.log`. Null, zero, full, dummy and veth pass live takeover, fault rollback and native return. Arena compat provides isolation, not verification.
> - `build.py` now compiles unchanged source, lowers effects, probes individual route methods, links and seals with no old source build script. Exact generated packages pass the three KVM fixtures: `results/package-generator-20261001/build-{char,dummy,veth}-kvm/guest.log` (five earlier targets). Veth mask is `0x92` (xmit, MAC, iflink). `veth_get_stats64` is excluded after the net effect pass aborts; raw log is under `build-veth/methods/veth_get_stats64/effects.log`.
> - `experiments/modules/batch/run.py --generated-packages` now attempts the package builder for every compiling row and loads only generated artifacts in workload fixtures. Coherent 4-vCPU KVM batch: `results/package-generator-20261001/batch-generated-complete/`; 19 rows, 5/5 earlier takeovers retained, 0 new. Summary: `batch-summary.md`.
> - BTF-checked plans and masks emit for all four published route structs. Executable wrappers cover file and net routes. Block scalar frames do not carry the native callback pointers; package builds now report that boundary instead of casting object handles to pointers. Blo [context excerpt ends]

Recorded command/input/tool observations:

- `package-generator-20261001/veth-generated-gro-kvm/guest.log`: [    0.000000] Linux version 7.1.8-00160-g77f43346be62 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #47 SMP PREEMPT_DYNAMIC Thu Oct  1 13:35:12 UTC 2026
- `package-generator-20261001/veth-generated-gro-kvm/command.txt`: image=/workspaces/repository/.build/kernel-x86_64/arch/x86/boot/bzImage
- `package-generator-20261001/veth-generated-gro-kvm/command.txt`: build=.build/kernel-x86_64

Observed results (source statements, including failed attempts):

- `package-generator-20261001/batch-generated-complete/class/drivers/char/mem.c/port_fops/compile.log`: /workspaces/repository/kernel/drivers/char/mem.c:381:7: error: call to undeclared function '__put_user'; ISO C99 and later do not support implicit function declarations [-Wimplicit-function-declaration]
- `package-generator-20261001/batch-generated-complete/class/drivers/char/mem.c/port_fops/compile.log`: /workspaces/repository/kernel/drivers/char/mem.c:381:18: error: call to undeclared function 'inb'; ISO C99 and later do not support implicit function declarations [-Wimplicit-function-declaration]
- `package-generator-20261001/veth-generated-gro-kvm/qemu-exit-code.txt`: 1
- `package-generator-20261001/veth-generated-gro-kvm/guest.log`: [    1.188872] i2c i2c-0: Memory type 0x07 not supported yet, not instantiating SPD
- `package-generator-20261001/veth-generated-gro-kvm/guest.log`: [    1.568119] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `package-generator-20261001.tar.gz:artifact-counts`: member_bytes=1354482935
- `package-generator-20261001.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=206
- `package-generator-20261001.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=37

The extract contains 16,846 observation/field/table rows from 132 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 31,137 regular files and read 1,001 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [package-generator-20261001.tar.gz.001.csv](package-generator-20261001.tar.gz.001.csv), [package-generator-20261001.tar.gz.002.csv](package-generator-20261001.tar.gz.002.csv), [package-generator-20261001.tar.gz.003.csv](package-generator-20261001.tar.gz.003.csv).
