# KOperation round 19: two more source entries

Normal x86 Kbuild commands from `.build/kernel-x86_64` rebuilt
`kernel/time/posix-timers.c` and `kernel/stop_machine.c` as LLVM IR with
Clang 18.1.3. The existing entry-closure, strict KOperation, U import,
M2 arena ABI, and line-location passes emitted BPF ELF for
`common_timer_wait_running` and `stop_machine_yield`. Each closure has one
`pause` KOperation and no data access: in this non-RT build the former
inlines `hrtimer_cancel_wait_running()` to `cpu_relax()`, and the latter's
weak source definition calls `cpu_relax()` directly. Both ignore their
pointer argument in the generated IR.

The pinned guest image is the round-16 `bzImage`, SHA-256
`0870cd80d1549ef532b569cd56f766138b176ae59986bcb6f8966e839eb1e539`.
Neither source file nor `include/linux/hrtimer.h` and
`include/linux/posix-timers.h` changed from the image's source commit
`72237ebe70b9` to this build. The `k_itimer` debug type in the rebuilt
POSIX-timer IR is 384 bytes with `it` at byte 224, matching BTF extracted
from this exact image in round 18. This is a check of relevant types only;
the exact image came from a shared dirty checkout.

Both generated `f_probe_entry` programs passed the stock verifier and
`BPF_PROG_TEST_RUN` in separate real four-vCPU KVM boots. Each JIT image
contained the bound native `pause; xor eax,eax` bytes once; each returned
zero, as expected from its source body. The guest identified itself as
Linux `7.1.8-00193-g72237ebe70b9-dirty`. See [coverage.tsv](coverage.tsv).
This extends the source-entry probe to three functions in three source units,
all with the same trivial `pause` semantics. It is not object takeover or
a timer/stop-machine differential test. Arena compat isolation is not
verification. Raw commands, IR, ELFs, verifier/JIT logs and guest output:
`results/p-kop-20261001/matching-image-19/`.

The fixed 139-candidate whole-tree loop was not rerun: its last measured
round-16 baseline remains **35 codegen, 0 verifier, 0 takeover**. Next
work is a matching-image closure with actual state access and typed pointer
provenance, plus the unresolved indirect callback ABI and `func_info`
relocation. No new lowering rule was added this round.
