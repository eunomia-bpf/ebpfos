# px3-user-store-interrupt-context-20261010-03.tar.gz

Recorded 2026-10-10 from `results/px3-user-store-interrupt-context-20261010-03.tar.gz`. Run date 2026-10-10 (name); workstream PX3. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/native-abi/user-store-interrupt-context/README.md](../../../experiments/proto/archive/native-abi/user-store-interrupt-context/README.md):

> Each sixteen-byte destination is resident writable user memory, NULL, or
> eight writable bytes followed by a resident read-only page. Both resident
> pages are touched before protection changes. The controller resets writable
> bytes to `0x55` and inspects all sixteen readable destination bytes against
> the payload `0xa0`…`0xaf`. Thirty-two repetitions cover each context/address
> combination. This extends the earlier kernel-destination negative control
> with a valid user destination and an IRQ-disabled task comparison.
>
> Result: `results/px3-user-store-interrupt-context-20261010-03/` completes
> **576 calls**, 288 per guest, including **192 actual hard timer entries**,
> with zero unexpected failures.
>
> | Entry / destination | Native nofault | Same admitted BPF helper |
> |---|---|---|
> | Task, IRQs enabled / resident | Success, 16 bytes written | Same |
> | Task, IRQs disabled / resident | Success, 16 bytes written | Same |
> | Either task entry / NULL | EFAULT, zero bytes written | Same |
> | Either task entry / eight-byte crossing | EFAULT, eight bytes remain written | Same |
> | Hard interrupt / resident | Success, 16 bytes written | EPERM, zero bytes written |
> | Hard interrupt / NULL | EFAULT, zero bytes written | EPERM, zero bytes written |
> | Hard interrupt / eight-byte crossing | EFAULT, eight bytes remain written | EPERM, zero bytes written |

Recorded command/input/tool observations:

- `px3-user-store-interrupt-context-20261010-03/bpf/linux-console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `px3-user-store-interrupt-context-20261010-03/bpf/guest-logs.tar.gz:kernel.log`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `px3-user-store-interrupt-context-20261010-03/build.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !7, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `px3-user-store-interrupt-context-20261010-03/bpf/linux-summary.txt.gz`: PX3_UCTX_DONE implementation=bpf cases=288 hard_calls=96 failures=0
- `px3-user-store-interrupt-context-20261010-03/build.log.gz`: 0000000000000477:  R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-user-store-interrupt-context-20261010-03/bpf/linux-console.log.gz`: PX3_UCTX_ADMISSION accepted=1 error=0
- `px3-user-store-interrupt-context-20261010-03/bpf/linux-console.log.gz`: PX3_UCTX_CASE method=bpf name=resident sample=0 kind=0 status=0 wanted=0 changed=16 expected_changed=16 changed_mask=65535 wrong=0 errors=0 calls=1 program_calls=1 cpu=0 timeout=0 irq_disabled=0 interrupt=0 hard=0 has_mm=1 same_task=1 changed_state=0 pagefault_before=0 pagefault_after=0 rcu_before=0 rcu_after=0 preempt_before=1 preempt_after=1
- `px3-user-store-interrupt-context-20261010-03/bpf/linux-console.log.gz`: PX3_UCTX_CASE method=bpf name=null sample=0 kind=0 status=-14 wanted=-14 changed=0 expected_changed=0 changed_mask=0 wrong=0 errors=0 calls=1 program_calls=1 cpu=0 timeout=0 irq_disabled=0 interrupt=0 hard=0 has_mm=1 same_task=1 changed_state=0 pagefault_before=0 pagefault_after=0 rcu_before=0 rcu_after=0 preempt_before=1 preempt_after=1
- `px3-user-store-interrupt-context-20261010-03/native/guest-logs.tar.gz:kernel.log`: [    1.503177] busybox (71) used greatest stack depth: 13808 bytes left
- `px3-user-store-interrupt-context-20261010-03/native/guest-logs.tar.gz:kernel.log`: [    1.611071] busybox (73) used greatest stack depth: 13800 bytes left
- `px3-user-store-interrupt-context-20261010-03/native/guest-logs.tar.gz:kernel.log`: [    4.439361] control (75) used greatest stack depth: 13688 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 20 regular files and read 15 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- px3-user-store-interrupt-context-20261010-03/measurements.csv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [px3-user-store-interrupt-context-20261010-03.tar.gz.001.csv](px3-user-store-interrupt-context-20261010-03.tar.gz.001.csv), [px3-user-store-interrupt-context-20261010-03.tar.gz.002.csv](px3-user-store-interrupt-context-20261010-03.tar.gz.002.csv), [px3-user-store-interrupt-context-20261010-03.tar.gz.003.csv](px3-user-store-interrupt-context-20261010-03.tar.gz.003.csv), [px3-user-store-interrupt-context-20261010-03.tar.gz.004.csv](px3-user-store-interrupt-context-20261010-03.tar.gz.004.csv).
