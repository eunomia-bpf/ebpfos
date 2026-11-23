# Finite execution witnesses for debug and compiler components

Question: do real applications enter the requested component versions on the frozen image?

Setup: existing component producer, retained Kbuild commands and source, c6426300d8 Native/AOT. Jobs 2104/2129 prepare the shmem component with Linux DEBUG_LIST/LIST_HARDENED and its existing list reporter; 2138 selects shmem_write_begin from that retained IR. Job 2160 prepares eventpoll with the same debug settings and retained reporter, rooted at __x64_sys_epoll_ctl. Native, AOT, the kernel configuration and applications stay as built. Hardware observations run in separate untimed guests.

| Version | Native witness | AOT witness | Scope |
|---|---|---|---|
| Debug shmem_write_begin, 2147/2148 | sh | sh | Successful real libbpf build |
| Debug epoll syscall, 2170/2171 | nginx | nginx | Real nginx/PostgreSQL/Redis services |
| Case2 logic filemap_get_entry, 2136/2137 | python3.12 | python3.12 | Successful real libbpf build controller |

All six hardware observations hit the armed JIT entry in the named task and complete. The full witness JSON retains task IDs, registers and observer results; witnesses.csv projects them. The case2 hit belongs to the Python build controller, not a claimed cc1 instruction. Earlier shmem_file_read_iter service witnesses 2130/2131 miss; those windows remain raw and receive no body-execution credit.

Limits: an entry hit establishes finite execution of that component, not execution of every internal checker. The shmem list-add path depends on transparent hugepages, which this image leaves disabled. The eventpoll component contains the Linux list-check implementation. Native and AOT fault captures now both record the injected error. All timing from hardware-observed windows includes observation overhead and stays out of the compilation-pair performance result.

Conclusion: positive real-application entry execution is established on both images. Fault detection and the completed selected/peer cost arms are reported below and in the linked retained-data export.

## Native fault window 2209

The actual loaded BPF program-info arrays and BTF locate the private Linux
__list_del_entry_valid_or_report subprogram, BTF function ID565. A separate
untimed guest stops at that entry in nginx PID109. The debugger observes a
healthy prev->next, changes it to entry+8, then resumes the existing Linux
checker. dmesg records the exact list_del corruption and WARNING in that
BPF body. The checker returns false at its real caller return address.

At that return point the debugger restores the original eight link bytes
and explicitly sets the return register to true, allowing the original unlink
to finish. Both memory-write replies and the register-write reply are OK.
This is fault injection followed by debugger repair, not automatic kernel
recovery. The repaired guest completes nginx, PostgreSQL, Redis and the
retained-value/database integrity checks; publication/restoration complete.
The full register, BTF, pointer and warning evidence is in fault-native-*.
No timing from this stopped guest is used for overhead claims.

Conclusion: the selected Linux debug component detects the injected error
while the repaired real-application guest completes.

## AOT fault and selected/peer costs, recovered at 20:05 UTC

Jobs 2212–2215 already completed all four original/debug windows, with one
trusted program and one entry published/restored per arm, all receipts zero.
Selected nginx throughput is Native 33279.28/31919.37 and AOT
28799.56/29323.55 req/s (original/debug); peers retain Pg/Redis throughput
and tails. Host-load peaks 11.35/36.22 and one window per version limit
causal cost attribution. AOT fault 2216 records nginx PID100 entering the
private Linux checker, its false return and Linux WARNING, then explicit
debugger link repair/forced true and completed guest. These arms need no
repeat. [Full tables, contexts and AOT fault evidence](../../measure/restore-wait-20261123/case1/analysis.md)
retain the distinction between ordinary costs and untimed debugger output.
