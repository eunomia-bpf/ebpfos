# Static call-site read of the restored isolation image

Setup: host reader1961/trial1795344004645204640 waited for the04 restored marker, then decoded inputs/aot.vmlinux with llvm-objdump-18. The marker records restoration11:30:18 UTC. The image is176,860,424 bytes, mtime1795245280000000000ns; the decoder returns0 and worker CC/LD/AR=0/0/0. Full decoded text is retained at raw/paper-host-disassembly-20261122/disassembly.txt.gz. No guest, compiler, kernel or image build ran.

| Static inventory | Count |
|---|---:|
| Direct call sites |143,558|
| Indirect call sites |6,179|
| Symbol labels containing calls |44,232|

These are machine call sites, including private copies, assembly and native code, not the six-number function denominator or execution counts. [All indirect sites](indirect-calls.csv), paginated [per-symbol counts](functions.csv) and [samples](samples.csv) retain addresses.

| Selected ordinary path | Direct | Indirect |
|---|---:|---:|
|ext4_file_write_iter|24|0|
|tcp_sendmsg|3|0|
|virtnet_poll|24|1|
|map_create|16|2|
|do_syscall_64|16|1|

The ordinary component calls are direct in the decoded examples: ext4_file_write_iter directly calls ext4_buffered_write_iter, ext4_should_use_dio, ext4_map_blocks and iomap_dio_rw. tcp_sendmsg directly calls lock_sock_nested, tcp_sendmsg_locked and release_sock. virtnet_poll directly calls virtqueue_get_buf_ctx, try_fill_recv, and private receive_buf/free_old_xmit copies. These sites do not call a version-selection routine first. The whole-image indirect count also includes Linux callbacks and tracepoint handlers; it would be incorrect to describe all6,179 as syscall dispatch or claim the image contains only one indirect call.

The known task-table exception is visible at do_syscall_64 addressffffffff81f9a1be: syscall number is shifted by3, the table pointer is loaded from offset0x9e0 of the task pointer, indexed and dereferenced, then `callq *%rsi`. This matches c642 arch/x86/entry/syscall_64.c's current->ebpfos_syscalls[unr](regs). The other16 calls in that symbol are direct. The image also retains x64_sys_call with336 direct calls and1 indirect site. Native callback indirection remains distinguishable from version selection.

Conclusion: decoded ordinary call examples remain direct, and syscall task-table dispatch has the expected indirect site. This is static evidence at named sites; it is neither dynamic application coverage nor a universal proof that no other dispatch path exists. No paper or coverage definition changes.
