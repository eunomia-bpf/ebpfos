# e1-service-allowlist-20261001.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/e1-service-allowlist-20261001.tar.gz`. Run date 2026-10-01 (name); workstream E1; stored allocation 73,728 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/e1-carrier/README.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/e1-carrier/README.md):

> Kernel `7cdde962e` exposes `ebpfos_effect_kfunc_allowed(u32 btf_id)`
> through `include/linux/ebpfos_services.h`. It checks membership in the
> 13-service BTF ID set and returns false when eBPFOS is disabled. The service
> registration filter still restricts these imports to admitted, sleepable
> syscall components.
> The production and KUnit service objects compile with this interface
> (`results/e1-service-allowlist-20261001/{build,kunit-object-final}.log`).
> The membership KUnit assertion passed in a real KVM guest after R renamed
> the set `ebpfos_l1_services` (`results/e1-admitted-l1-20261001/guest.log`,
> 2/2 service tests).

Recorded command/input/tool observations:

- `e1-service-allowlist-20261001/kunit-guest/guest.log`: [    0.000000] Linux version 7.1.8-00118-g7cdde962e973-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #5 SMP PREEMPT_DYNAMIC Thu Oct  1 09:11:34 UTC 2026

Observed results (source statements, including failed attempts):

- `e1-service-allowlist-20261001/kunit-guest/guest.log`: [    1.664744] faux_driver regulatory: Direct firmware load for regulatory.db failed with error -2
- `e1-service-allowlist-20261001/kunit-guest/guest.log`: [    1.685676] # ebpfos-effect-services: pass:2 fail:0 skip:0 total:2
- `e1-service-allowlist-20261001/kunit-guest/guest.log`: [    1.687435] # Totals: pass:2 fail:0 skip:0 total:2
- `e1-service-allowlist-20261001/kunit-build-final.log`: CC      block/blk-timeout.o
- `e1-service-allowlist-20261001/kunit-build-final.log`: CC      arch/x86/boot/compressed/error.o
- `e1-service-allowlist-20261001/kunit-build-final.log`: Kernel: arch/x86/boot/bzImage is ready  (#5)
- `e1-service-allowlist-20261001/after-r-build.log`: Kernel: arch/x86/boot/bzImage is ready  (#6)
- `e1-service-allowlist-20261001/kunit-guest/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1
- `e1-service-allowlist-20261001/kunit-guest/guest.log`: processed 6 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0
- `e1-service-allowlist-20261001/kunit-guest/guest.log`: PROGRAM e1_copy_from_user_stack PASS fd=4
- `e1-service-allowlist-20261001/kunit-guest/guest.log`: LOAD_RESULT 0
- `e1-service-allowlist-20261001/admitted-run.log`: E1_RUN=/workspaces/repository/results/e1-admitted-l1-20261001 QEMU_RC=1
- `e1-service-allowlist-20261001/kunit-build.log`: CC      kernel/panic.o

The extract contains 17 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 15 regular files and read 11 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [e1-service-allowlist-20261001.tar.gz.key-001.csv](e1-service-allowlist-20261001.tar.gz.key-001.csv).
