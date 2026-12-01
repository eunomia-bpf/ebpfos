# r-shared-route-20261004.tar.gz

Recorded 2026-10-10 from `results/r-shared-route-20261004.tar.gz`. Run date 2026-10-04 (name); workstream R; stored allocation 417,792 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/m2-busybox-f696-round-detail.md](../../../docs/history/m2-busybox-f696-round-detail.md):

> - `9e3eed14da86` (per-function cut, pass `b691a79765ff`, driver `unrecorded`, sections on, guest features `b10f15f42304`): compiled **857/1031**, stock verified **140/1031** (ordinary 857/140; dead-entry retry +0/+0); vs prior +2 compiled / +0 verified (both new objects lack the cleaned stack pair, so 0 gains attributable to this pass); first failures: verifier_pointer_type=412, unmapped_x86_operation=94, verifier_invalid_access=72, libbpf_open_failed=68, verifier_unknown_opcode=65, verifier_reject=44, unresolved_external_btf=37, llvm_error=19, libbpf_load_failed=19, unmapped_inline_asm=18, codegen_failed=11, bpf_return_abi=10, bpf_call_abi=8, builtin_memcpy=6, backend_select=6, entry_failed=2; x86 opcode/section split: opcode:pushf=33, section:.altinstructions=21, opcode:cli=9, section:__ex_table=7, opcode:sti=5 (all); hub table, denied native imports: 360 load cases; static native sites: 3441 in compiled objects, 266 in admitted objects; 9 four-vCPU KVM batches; raw `results/p-asm-lifter-20261004/dead-stackframes/canonical-cut`. Arena compat isolates; it does not verify.
> - `4cc2a32269a2` (per-function cut, pass `4cc2a32269a2`, driver `4cc2a322`, sections on, guest features `b10f15f42304`): compiled **853/1031**, stock verified **137/1031** (ordinary 853/135; dead-entry retry +0/+2); vs prior +0 compiled / +0 verified; first failures: verifier_pointer_type=390, unmapped_x86_operation=90, verifier_invalid_access=72, libbpf_open_failed=70, verifier_unknown_opcode=64, verifier_reject=62, unresolved_external_btf=38, llvm_err [context excerpt ends]

Recorded command/input/tool observations:

- `r-shared-route-20261004/final25/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #11 SMP PREEMPT Sun Oct  4 09:34:37 UTC 2026
- `r-shared-route-20261004/diagnostic129/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #11 SMP PREEMPT Sun Oct  4 09:34:37 UTC 2026
- `r-shared-route-20261004/final25-selected/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #11 SMP PREEMPT Sun Oct  4 09:34:37 UTC 2026

Observed results (source statements, including failed attempts):

- `r-shared-route-20261004/final25/console.log`: COMPOSED_RESULT selected=25 substituted=25 exercised=22 compiled_calls=570 fallbacks=0 native_imports=0 trace_calls=48040 native_trace_calls=40889 share=0.011865 first_divergence=-1
- `r-shared-route-20261004/diagnostic129/console.log`: libbpf: prog 'ebpfos_function_entry': BPF program load failed: -EACCES
- `r-shared-route-20261004/final25/console.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `r-shared-route-20261004/final25/console.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `r-shared-route-20261004/final25/console.log`: libbpf: BTF loading error: -EINVAL
- `r-shared-route-20261004/final25-selected/console.log`: [27] VAR dummy_ksym type_id=0 linkage=1 Invalid type_id
- `r-shared-route-20261004/final25-selected/console.log`: COMPOSED_RESULT selected=25 substituted=25 exercised=22 compiled_calls=480 fallbacks=0 native_imports=0 trace_calls=45715 native_trace_calls=40064 share=0.010500 first_divergence=-1
- `r-shared-route-20261004/final25-selected/guest-result.txt`: done_second=11

The extract contains 954 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 11 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Reader inspection version: 7.

CSV extracts: [r-shared-route-20261004.tar.gz.001.csv](r-shared-route-20261004.tar.gz.001.csv).
