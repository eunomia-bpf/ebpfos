# lk-bound-import-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-bound-import-20261005.tar.gz`. Run date 2026-10-05 (name); lane LK; stored allocation 49,152 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> **R/U/I/M3/S native-binding handoff (2026-10-05):** U's C++
> `u-bound-imports` table and IPI rules now skip declarations marked
> `ebpfos.component.import`. Preserve this classification through both explicit
> lowering and automatic optimization callbacks; native-only edges still lower.
> Actual mixed cut/dispatch + old U produces six wrong results and six
> uncounted native calls per mode. New U passes all 48 comparisons over both
> modes, six counted native calls and zero misbindings per mode; 120 total
> before/after host comparisons, current-only 72. Real IPI component/native
> controls, ABI/address/BTF negatives and unchanged caches/prototypes pass.
> Canonical four-vCPU #24: old pending object opens as native kfuncs then fails
> missing kernel BTF, rc -22; new pending object correctly refuses at open,
> rc -2. **Both 0 loaded / 0 admitted / no execution**. The late ordinary
> provider oracle after new U on unchanged #108 passes **24 CPU 0–3 comparisons /
> 1 program / 4 fixture functions / global 4, static 0 / copies 4 / duplication
> 1.0 / scope joins 0 / verification 408 us**. **Costs unmeasured / linked
> composed 0 / BusyBox gain 0**; R's separate array count stays 18/1,062.
> General non-sleepable L1 import emission/full publication remain open. Raw
> `results/lk-bound-import-20261005.tar.gz`, including both pending-load failures;
> own temporary outputs removed and evidence archived. No deleted producer,
> kernel/verifier change, native authority or body rewrite.

Recorded command/input/tool observations:

- `lk-bound-import-20261005/oracle-kvm/console.log`: [    0.000000] Linux version 7.1.8-00303-g48cdc9785170 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #108 SMP PREEMPT_DYNAMIC Mon Oct  5 03:50:19 UTC 2026
- `lk-bound-import-20261005/oracle-kvm/guest-command.txt`: qemu-system-x86_64 -enable-kvm -machine q35 -cpu host -smp 4 -m 3G -kernel /workspaces/repository/.build/kernel-x86_64/arch/x86/boot/bzImage -initrd /workspaces/repository/.build/lk-component-linker/component-admission/initramfs.gz -append 'console=ttyS0 panic=-1 kunit.enable=0' -nographic -no-reboot
- `lk-bound-import-20261005/oracle-kvm/compiler.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `lk-bound-import-20261005/current-only.log`: libbpf: failed to find BTF for extern 'b' [9] section: -2
- `lk-bound-import-20261005/direct-controls/return-abi.log`: component cut import ABI mismatch: foo
- `lk-bound-import-20261005/oracle-kvm/console.log`: [    1.462432] i2c i2c-0: Memory type 0x07 not supported yet, not instantiating SPD
- `lk-bound-import-20261005/oracle-kvm/console.log`: [    1.861787] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `lk-bound-import-20261005/oracle-kvm/console.log`: [    1.867506] busybox (82) used greatest stack depth: 13848 bytes left
- `lk-bound-import-20261005.tar.gz:artifact-counts`: member_bytes=288310
- `lk-bound-import-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_1=4
- `lk-bound-import-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=5

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 71 regular files and read 48 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- lk-bound-import-20261005/oracle-kvm/test-returns.tsv: no unambiguous named header; cells retained by position, column meanings need review
- lk-bound-import-20261005/current-only/test-returns.tsv: no unambiguous named header; cells retained by position, column meanings need review
- lk-bound-import-20261005/test-returns.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [lk-bound-import-20261005.tar.gz.001.csv](lk-bound-import-20261005.tar.gz.001.csv).
