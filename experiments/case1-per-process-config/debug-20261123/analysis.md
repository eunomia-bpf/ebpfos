# Finite execution witnesses for debug and compiler components

Question: do real applications enter the requested component versions on the frozen image?

Setup: existing component producer, retained Kbuild commands and source, c6426300d8 Native/AOT. Jobs 2104/2129 prepare the shmem component with Linux DEBUG_LIST/LIST_HARDENED and its existing list reporter; 2138 selects shmem_write_begin from that retained IR. Job 2160 prepares eventpoll with the same debug settings and retained reporter, rooted at __x64_sys_epoll_ctl. Native, AOT, the kernel configuration and applications stay as built. Hardware observations run in separate untimed guests.

| Version | Native witness | AOT witness | Scope |
|---|---|---|---|
| Debug shmem_write_begin, 2147/2148 | sh | sh | Successful real libbpf build |
| Debug epoll syscall, 2170/2171 | nginx | nginx | Real nginx/PostgreSQL/Redis services |
| Case2 logic filemap_get_entry, 2136/2137 | python3.12 | python3.12 | Successful real libbpf build controller |

All six hardware observations hit the armed JIT entry in the named task and complete. The full witness JSON retains task IDs, registers and observer results; witnesses.csv projects them. The case2 hit belongs to the Python build controller, not a claimed cc1 instruction. Earlier shmem_file_read_iter service witnesses 2130/2131 miss; those windows remain raw and receive no body-execution credit.

Limits: an entry hit establishes finite execution of that component, not execution of every internal checker. The shmem list-add path depends on transparent hugepages, which this image leaves disabled. The eventpoll component contains the Linux list-check implementation, but an actual injected corruption and captured error have not yet been measured. All timing from hardware-observed windows includes observation overhead and stays out of the compilation-pair performance result.

Conclusion: positive real-application entry execution is established on both images. Debug fault detection and its selected/peer cost remain open.
