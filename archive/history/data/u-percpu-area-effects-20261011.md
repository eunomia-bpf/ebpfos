# u-percpu-area-effects-20261011

Recorded 2026-10-10 from `results/u-percpu-area-effects-20261011`. Run date 2026-10-11 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is u percpu area effects 20261011. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `u-percpu-area-effects-20261011/registration/registration-serial.log.gz`: Booting from ROM...Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #16 SMP PREEMPT Sun Oct 11 09:14:55 UTC 2026
- `u-percpu-area-effects-20261011/registration/dmesg.txt.gz`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #16 SMP PREEMPT Sun Oct 11 09:14:55 UTC 2026

Observed results (source statements, including failed attempts):

- `u-percpu-area-effects-20261011/first/artifacts/u-percpu-area-effects/build-all.log.gz`: 5044 _raw_spin_trylock assembly-requirements error: unlowered x86 assembly: opcode=CALL64pcrel32; call requires a linked scalar C register ABI in _raw_spin_trylock at line 2149889717
- `u-percpu-area-effects-20261011/first/artifacts/u-percpu-area-effects/build-all.log.gz`: 11053 copy_from_kernel_nofault assembly-requirements error: unlowered x86 assembly: function reads incoming state not bound by its caller ABI: unbound.register.8 in copy_from_kernel_nofault
- `u-percpu-area-effects-20261011/registration/registration-serial.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `u-percpu-area-effects-20261011/registration/registration-serial.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `u-percpu-area-effects-20261011/registration/dmesg.txt.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `u-percpu-area-effects-20261011/first/artifacts/u-percpu-area-effects/kernel-build-all.log.gz`: Kernel: arch/x86/boot/bzImage is ready  (#16)
- `u-percpu-area-effects-20261011/first/artifacts/u-percpu-area-effects/build.log.gz`: 5044 _raw_spin_trylock assembly-requirements error: unlowered x86 assembly: opcode=CALL64pcrel32; call requires a linked scalar C register ABI in _raw_spin_trylock at line 2149889717
- `u-percpu-area-effects-20261011/first/artifacts/u-percpu-area-effects/build.log.gz`: 11053 copy_from_kernel_nofault assembly-requirements error: unlowered x86 assembly: function reads incoming state not bound by its caller ABI: unbound.register.8 in copy_from_kernel_nofault

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 340 regular files and read 88 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-percpu-area-effects-20261011.001.csv](u-percpu-area-effects-20261011.001.csv).
