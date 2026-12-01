# lk-unified-subprograms-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-unified-subprograms-20261005.tar.gz`. Run date 2026-10-05 (name); workstream LK; stored allocation 299,008 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> **R/I/P/V unified helper handoff (2026-10-05):** the only link failure in R's
> completed c775 report is `cputime_adjust`: P's private MC division helper has
> instructions but no ELF FUNC. The frozen R recipe omits LK's late C++ finalizer.
> `prepare_unified.py` now snapshots/builds `subprograms.cpp` and its header and
> adds `ebpfos-component-subprograms,verify` as the last lowering step, after map
> finalization. Only these recipe hunks are staged; R's existing default-mode
> edit remains its own. All 15 frozen plugins build, six orchestration controls
> pass, and the real division helper control is idempotent. Actual cached-unit
> replay exactly reproduces R's baseline ELF; finalization adds local
> `p.lift.div64` with unchanged `.text` and `fentry/cputime_adjust` bytes.
> Four-vCPU KVM on R's exact c775 instrumented image confirms **old relocation
> -4005 -> stock rejection `R3 type=scalar expected=fp` into
> `ebpfos_function_entry`**, verification **5,182 us**. No budget/authority/ELF
> repair; cached source unchanged. **Programs loaded 0 / admitted functions 0 /
> costs unmeasured / linked BusyBox composed 0 / BusyBox gain 0 / scope joins 0**.
> R's separate count stays **16 clean running / 19 bound of 1,009**. This clears
> one real link barrier, not the pointer or native-permission clusters. General
> L1 import emission and linked publication remain open. Raw
> `results/lk-unified-subprograms-20261005.tar.gz`; own completed build outputs
> removed, existing matching image reused, deleted generators remain absent.

Recorded command/input/tool observations:

- `lk-unified-subprograms-20261005/kvm/compiler.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `lk-unified-subprograms-20261005/kvm/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Mon Oct  5 15:32:17 UTC 2026
- `lk-unified-subprograms-20261005/kvm/guest-command.txt`: qemu-system-x86_64 -enable-kvm -machine q35 -cpu host -smp 4 -m 3G -kernel /workspaces/repository/.build/r-c775-route/native-image/arch/x86/boot/bzImage -initrd /workspaces/repository/.build/lk-component-linker/component-admission/initramfs.gz -append 'console=ttyS0 panic=-1 kunit.enable=0' -nographic -no-reboot

Observed results (source statements, including failed attempts):

- `lk-unified-subprograms-20261005/kvm/console.log`: libbpf: prog 'ebpfos_program': failed to relocate calls: -4005
- `lk-unified-subprograms-20261005/kvm/console.log`: libbpf: prog 'ebpfos_program': BPF program load failed: -EINVAL
- `lk-unified-subprograms-20261005/baseline/config.json`: whole_steps[0].passes=ebpfos-indirect-candidates,verify
- `lk-unified-subprograms-20261005/baseline/config.json`: pre_entry_steps[0].passes=ebpfos-btf-types,verify
- `lk-unified-subprograms-20261005/baseline/config.json`: steps[0].passes=p-loop-iterators,p-loop-steps,verify
- `lk-unified-subprograms-20261005/private-control.log`: LK_PRIVATE_SUBPROGRAMS_HOST_PASS actual MC DIV64 helper gains local FUNC and lowered-ABI BTF; executable bytes identical; repeated pass identical; no KVM claim
- `lk-unified-subprograms-20261005/replay.log`: LK_UNIFIED_SUBPROGRAMS_HOST_PASS {"function": "cputime_adjust", "added_local_functions": ["p.lift.div64"], "executable_bytes_unchanged": true, "cached_source_unchanged": true, "reference_reproduced": true, "admitted": null, "running": null}
- `lk-unified-subprograms-20261005/summary.json`: admitted_functions=0

The extract contains 543 observation/field/table rows from 17 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 115 regular files and read 78 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [lk-unified-subprograms-20261005.tar.gz.001.csv](lk-unified-subprograms-20261005.tar.gz.001.csv).
