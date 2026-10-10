# i-pointer-entry-20261005.tar.gz

Recorded 2026-10-10 from `results/i-pointer-entry-20261005.tar.gz`. Run date 2026-10-05 (name); lane I; stored allocation 41,603,072 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/README.md](../../../docs/history/runtime-before-end-state/README.md):

> Publication finds the global `ebpfos_function_entry` in verified `func_info`,
> checks its prototype against the native target with stock BTF matching, and
> selects its stock JIT subprogram. If the object instead exposes a checked
> FENTRY context root, publication creates a native C entry using that target's
> stock BTF function model and architecture argument marshaller. That entry
> calls the actual checked root under the same lease; it never invokes a static
> subprogram outside the caller facts that verification checked. No
> caller-supplied code address, custom JIT, interpreter or verifier is used.
> The old context slot rejects direct typed exports and retains context roots.
> This context backend lands in kernel `4a73cdb32`. Its native lease/return,
> pointer-channel, fault, drain and rebind tests pass in four-vCPU KVM under
> `results/s-leased-btf-entry-20261005/run-c/` (31 positive fixture loads).
> I's C++ publisher now emits the checked borrowed-pointer channel from LLVM
> types and binary BTF. Its actual emitted object passes stock verification and
> 4,000 native pointer/NULL differential calls, including rebind and separate
> fault status with fresh-admission rollback, in four-vCPU
> KVM (`results/i-pointer-entry-20261005/native-kvm/`). Reachable pointer-return
> helpers are static in both IR and BTF; only the checked root is entered.
> This is one diagnostic fixture, excluded from the BusyBox running count.
> The matching full-cohort substitution counts are recorded in
> NATIVE-COHORT.md; this fixture establishes no cohort gain.
> The compiler now selects the same checked-root ba [context excerpt ends]

Recorded command/input/tool observations:

- `i-pointer-entry-20261005/native-kvm/console.log`: Booting from ROM...Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #59 SMP PREEMPT Mon Oct  5 09:06:43 UTC 2026
- `i-pointer-entry-20261005/native-kvm/pointer-rebind-console.log`: Booting from ROM...Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #58 SMP PREEMPT Mon Oct  5 08:59:57 UTC 2026
- `i-pointer-entry-20261005/native-kvm/source-global-rejection-console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #57 SMP PREEMPT Mon Oct  5 08:54:26 UTC 2026

Observed results (source statements, including failed attempts):

- `i-pointer-entry-20261005/native-kvm/source-global-rejection-console.log`: libbpf: prog 'ebpfos_program': BPF program load failed: -EINVAL
- `i-pointer-entry-20261005/native-kvm/source-global-rejection-console.log`: libbpf: prog 'ebpfos_program': failed to load: -EINVAL
- `i-pointer-entry-20261005/native-kvm/console.log`: Unknown kernel command line parameters "nokaslr", will be passed to user space.
- `i-pointer-entry-20261005/native-kvm/console.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `i-pointer-entry-20261005/native-kvm/console.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `i-pointer-entry-20261005/route-tests.log`: test_void_result_preserves_actual_type (test_route_publish.PublishTest.test_void_result_preserves_actual_type) ... ok
- `i-pointer-entry-20261005/route-tests.log`: test_context_entry_propagates_fault_separately_from_scalar_result (test_route_slot.SlotTest.test_context_entry_propagates_fault_separately_from_scalar_result) ... ok
- `i-pointer-entry-20261005/route-tests.log`: test_unsupported_current_slot_abis_fail_explicitly (test_route_slot.SlotTest.test_unsupported_current_slot_abis_fail_explicitly) ... ok

The extract contains 96,261 observation/field/table rows from 1836 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 30,885 regular files and read 16,373 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- i-pointer-entry-20261005/cohort/koperation-data/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- i-pointer-entry-20261005/cohort/koperation-data/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [i-pointer-entry-20261005.tar.gz.001.csv](i-pointer-entry-20261005.tar.gz.001.csv), [i-pointer-entry-20261005.tar.gz.002.csv](i-pointer-entry-20261005.tar.gz.002.csv), [i-pointer-entry-20261005.tar.gz.003.csv](i-pointer-entry-20261005.tar.gz.003.csv), [i-pointer-entry-20261005.tar.gz.004.csv](i-pointer-entry-20261005.tar.gz.004.csv), [i-pointer-entry-20261005.tar.gz.005.csv](i-pointer-entry-20261005.tar.gz.005.csv), [i-pointer-entry-20261005.tar.gz.006.csv](i-pointer-entry-20261005.tar.gz.006.csv), [i-pointer-entry-20261005.tar.gz.007.csv](i-pointer-entry-20261005.tar.gz.007.csv), [i-pointer-entry-20261005.tar.gz.008.csv](i-pointer-entry-20261005.tar.gz.008.csv), [i-pointer-entry-20261005.tar.gz.009.csv](i-pointer-entry-20261005.tar.gz.009.csv), [i-pointer-entry-20261005.tar.gz.010.csv](i-pointer-entry-20261005.tar.gz.010.csv), [i-pointer-entry-20261005.tar.gz.011.csv](i-pointer-entry-20261005.tar.gz.011.csv), [i-pointer-entry-20261005.tar.gz.012.csv](i-pointer-entry-20261005.tar.gz.012.csv), [i-pointer-entry-20261005.tar.gz.013.csv](i-pointer-entry-20261005.tar.gz.013.csv).
