# e1-phase2-page-volatile-20261001.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/e1-phase2-page-volatile-20261001.tar.gz`. Run date 2026-10-01 (name); workstream E1; stored allocation 6,619,136 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/e1-carrier/README.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/e1-carrier/README.md):

> | Operation kind | Current evidence and needed boundary |
> |---|---|
> | Page alloc/count/put; anonymous buffer release/confirm | Arena allocation/free load on stock 7.1.8. The source `anon_pipe_buf_release` is used; anonymous confirm returns success locally. Refcount decrement is non-atomic and needs a working component lock. Clang 18.1.3 failed to select atomic load and fetch-sub on arena state: `Cannot select: ... AtomicLoad ... addrspace 1` and `Cannot select: ... AtomicLoadSub`. Raw compiler logs: `results/e1-phase2-page-service-20261001/write.clang.log`, `results/e1-phase2-page-volatile-20261001/write.clang.log`. |
> | Pipe destruction | Local code frees ring pages, a one-page buffer allocation, temporary pages, and the pipe arena page; the Linux user accounting, UID and watch-queue effects are outside this reduced scope. It is not a complete `free_pipe_info` implementation. |
> | Spin lock/unlock (2), mutex lock/unlock (2) | Stock `bpf_res_spin_lock`/unlock load on a map value (26 processed insns), but the arena-pointer variant fails `arg#0 doesn't point to map value or allocated object`. A map-value spin lock does not implement a Linux sleeping mutex or preserve all state inside one arena. L1 needs an arena-capable lock and a sleep/wait contract. |
> | Iterator copy in/out (2) | In a syscall program, `bpf_copy_from_user` into a stack buffer loads (6 insns); into an arena pointer fails `R1 type=arena expected=fp, pkt, pkt_meta, map_key, map_value, mem, ringbuf_mem, buf, trusted_ptr_, ctx`. `bpf_probe_write_user` fails `program of this type cannot use helper bpf_probe_write_user#36`. Full `iov_iter` copy and the return/partial-copy semantics need a typed L1 service or an explicitly staged implementation; the stub does neither. |
> | Poll registration, wakeup, async notification, wait (4) | No upstream arena-aware pipe waitqueue/poll/fasync equivalent was demonstrated. These remain typed L1 runtime crossings. |
> | Signal pending and delivery (2) | Pending check remains a stub. `bpf_send_signal` in socket and syscall write variants fails `program of this type cannot use helper bpf_send_signal#109`; signal delivery needs a typed host crossing. |

Recorded command/input/tool observations:

- `e1-phase2-page-volatile-20261001/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #1 SMP PREEMPT Thu Oct  1 07:43:39 UTC 2026
- `e1-phase2-page-volatile-20261001/clang-version.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `e1-phase2-page-volatile-20261001/write.clang.log`: 0.	Program arguments: clang -target bpf -O2 -g -I /workspaces/repository/experiments/e1-carrier -I /workspaces/repository/results/e1-phase2-page-volatile-20261001 -c /workspaces/repository/experiments/e1-carrier/entry_write.c -o /workspaces/repository/results/e1-phase2-page-volatile-20261001/write.o
- `e1-phase2-page-volatile-20261001/write.clang.log`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `e1-phase2-page-volatile-20261001/read.clang.log`: 0.	Program arguments: clang -target bpf -O2 -g -I /workspaces/repository/experiments/e1-carrier -I /workspaces/repository/results/e1-phase2-page-volatile-20261001 -c /workspaces/repository/experiments/e1-carrier/entry_read.c -o /workspaces/repository/results/e1-phase2-page-volatile-20261001/read.o
- `e1-phase2-page-volatile-20261001/read.clang.log`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `e1-phase2-page-volatile-20261001/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `e1-phase2-page-volatile-20261001/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `e1-phase2-page-volatile-20261001/guest.log`: COMPILE_FAIL write
- `e1-phase2-page-volatile-20261001/write.clang.log`: fatal error: error in backend: Cannot select: 0x5c5f3350f3e0: i64,ch = AtomicLoadSub<(load store seq_cst (s32) on %ir.4)> 0x5c5f3350fc30:1, 0x5c5f3350fc30, Constant:i64<1>, experiments/e1-carrier/arena_services.h:15:9
- `e1-phase2-page-volatile-20261001/qemu-exit-code.txt`: 1
- `e1-phase2-page-volatile-20261001/guest.log`: Command line: console=ttyS0 init=/init panic=-1
- `e1-phase2-page-volatile-20261001/guest.log`: Kernel command line: console=ttyS0 init=/init panic=-1
- `e1-phase2-page-volatile-20261001/write.clang.log`: 4.	Running pass 'BPF DAG->DAG Pattern Instruction Selection' on function '@e1_put_page'
- `e1-phase2-page-volatile-20261001/write.clang.log`: clang: error: clang frontend command failed with exit code 70 (use -v to see invocation)
- `e1-phase2-page-volatile-20261001/read.clang.log`: fatal error: error in backend: Cannot select: 0x586985d6f540: i64,ch = AtomicLoadSub<(load store seq_cst (s32) on %ir.4)> 0x586985d6fd90:1, 0x586985d6fd90, Constant:i64<1>, experiments/e1-carrier/arena_services.h:15:9
- `e1-phase2-page-volatile-20261001/read.clang.log`: 3.	Running pass 'Function Pass Manager' on module '/workspaces/repository/experiments/e1-carrier/entry_read.c'.
- `e1-phase2-page-volatile-20261001/read.clang.log`: 4.	Running pass 'BPF DAG->DAG Pattern Instruction Selection' on function '@e1_put_page'
- `e1-phase2-page-volatile-20261001/read.clang.log`: clang: error: clang frontend command failed with exit code 70 (use -v to see invocation)

The extract contains 22 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 34 regular files and read 9 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [e1-phase2-page-volatile-20261001.tar.gz.key-001.csv](e1-phase2-page-volatile-20261001.tar.gz.key-001.csv).
