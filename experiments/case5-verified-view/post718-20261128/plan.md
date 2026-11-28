# Case5 post7.1.8 shared file-position regression

The post7.1.8[upstream review selftest](https://lists.openwall.net/linux-kernel/2026/10/27/275) by Gregory Price supplies two cases:shared memfd reads and writes must deliver each record exactly once and leave the correct file size/position. Keep its136-line source unchanged,fourthreads,16384records/thread. The linked[reviewed v3 fix](https://lists.openwall.net/linux-kernel/2026/10/31/492) adds FMODE_ATOMIC_POS at memfd creation. This is an ordinary private-file correctness regression,not a safety or isolation escape test. No upstream fix is installed in this experiment.

This source is a mailing-list proposed selftest,not a claimed mainline file:the torvalds/master memfd_pos.c URL returned404 at selection. The review thread and source are retained. Frozen c642 memfd.c:485 sets LSEEK/PREAD/PWRITE without ATOMIC_POS;actual frozen-image failures remain to be observed. A race that happens not to reproduce stays pass;no retries or interleaving changes. The baseline source defect is older than7.1.8;the repair and test were posted after7.1.8. Neither the later patch date nor source inspection proves runtime failure.

Extend the existing view.py userland build and application runner. Build only this C userspace program with the pinned existing kselftest harness;no kernel/image/Native/component/compiler/verifier/JIT rebuild. The original13-program mm suite is not repeated. Both arms run this same two-case executable once with the existing40s program timeout:

- aot-out,outside the view,on the frozen AOT image;
- aot-census-view,inside the existing census-selected verified view,on the same frozen AOT image.

Both use the established4096MiB/fourvCPU placement,the existing e4 service disk in snapshot mode,the same overlay/container hook,nginx and trusted peer services. Select --selftest-group post718;no gVisor/VM repeat. Preserve actual program TAP/assertions/returncodes,publication/restoration/tier observations,container/cgroup identity,service integrity and host load. Nonzero expected selftest outcomes do not turn into a failed launcher or get dropped. No added admission decision or runtime check.

The retained view image.tsv has no memfd_alloc_file,shmem_file_read_iter,ksys_read or ksys_write row at selection. Actual binding receipts remain authoritative;being inside this offered verified subset does not prove every reached function is verified or repair missing file-position serialization. Report same failures in both arms as such;never infer prevention from compilation,load0,program0,missing tests,SKIP or absent raw. A single run's services are absolute observations,not a new performance comparison.

Build command:view.py --build-reproducers --selftest-group post718 --tree T --out T/raw/case5-post718-20261128/build. Arm command:view.py --selftest-group post718 --tree T --guest-memory-mib4096 --arm aot-out|aot-census-view --run case5-post718-20261128-ARM --out T/raw/case5-post718-20261128/ARM,with option and value separated normally. T=/workspaces/store/trees/edit-loop-native. Results remain under this existing case5 experiment;each arm runs once.
