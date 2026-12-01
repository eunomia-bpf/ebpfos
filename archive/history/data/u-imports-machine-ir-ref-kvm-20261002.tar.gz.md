# u-imports-machine-ir-ref-kvm-20261002.tar.gz

Recorded 2026-10-10 from `results/u-imports-machine-ir-ref-kvm-20261002.tar.gz`. Run date 2026-10-02 (name); workstream U; stored allocation 19,722,240 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/u-imports/P-MACHINE-ASM-FRONTIER.md](../../archive/experiments/u-imports/P-MACHINE-ASM-FRONTIER.md):

> The original import and codegen measurements remain 141/346 C imports
> compiled in, 799 unbound cross-subsystem C edges, 26 unadmitted-state
> closures, five codegen failures, and six BPF ELFs. No compiled export or
> native donor was bound; the static edges are not runtime `D_L`. A fresh
> four-vCPU KVM guest retried all six current ELFs: three missing external
> BTF, one untyped entry, and two map-only loads with no recognized program.
> **Zero programs reached the stock verifier; none executed or took over.**
> Raw guest log: `results/u-imports-machine-ir-ref-kvm-20261002/guest.log`.
> The guest used Linux `7.1.8-00193-g72237ebe70b9-dirty`, SHA-256 image
> `0870cd80d1549ef532b569cd56f766138b176ae59986bcb6f8966e839eb1e539`;
> it is newer than P's IR snapshot, so layout parity was not re-established.
> Arena compat supplies isolation, not verification.

Recorded command/input/tool observations:

- `u-imports-machine-ir-ref-kvm-20261002/guest.log`: [    0.000000] Linux version 7.1.8-00193-g72237ebe70b9-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #65 SMP PREEMPT_DYNAMIC Thu Oct  1 23:04:35 UTC 2026

Observed results (source statements, including failed attempts):

- `u-imports-machine-ir-ref-kvm-20261002/guest.log`: libbpf: prog 'bad_file_open': failed to load: -22
- `u-imports-machine-ir-ref-kvm-20261002/guest.log`: libbpf: failed to load object '/objects/u_ir_ref__fs_bad_inode_c_bad_file_ops__auto.o'
- `u-imports-machine-ir-ref-kvm-20261002/qemu-exit-code.txt`: 0
- `u-imports-machine-ir-ref-kvm-20261002/guest.log`: [    1.838662] i2c i2c-0: Memory type 0x07 not supported yet, not instantiating SPD
- `u-imports-machine-ir-ref-kvm-20261002/guest.log`: [    2.179080] kwatchdog (80) used greatest stack depth: 15584 bytes left
- `u-imports-machine-ir-ref-kvm-20261002.tar.gz:artifact-counts`: regular_files=24
- `u-imports-machine-ir-ref-kvm-20261002.tar.gz:artifact-counts`: member_bytes=24201952
- `u-imports-machine-ir-ref-kvm-20261002.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=6

The extract contains 44 observation/field/table rows from 2 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 24 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-imports-machine-ir-ref-kvm-20261002.tar.gz.001.csv](u-imports-machine-ir-ref-kvm-20261002.tar.gz.001.csv).
