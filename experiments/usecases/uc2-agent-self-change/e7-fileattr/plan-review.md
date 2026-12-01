# E7 plan review

The initial review of the earlier effects-gated plan is historical and superseded by the maintainer's2026-11-04 instruction. E7 must not import, call, build or run verifier/. No earlier request for a forward-effects verdict applies now.

Fresh reviewer e7_fileattr_plan_review independently confirmed trace2 launch rc0,1,000 GETFLAGS calls and exactly1,000 fileattr_fill_flags<-ext4_fileattr_get lines, and the published rung1 verified receipt. The unchanged support-image comparison is local paired evidence, not stock superiority. Equal outputs or faster timings alone do not prove selected execution.

The revised review found a splice error in the unexecuted instrumentation/controller source: the end of trace_proof and main had been lost. That source was repaired before the code commit/new execution. It also confirmed no effects/verifier/ import or call in the revised run.py/shared preparation path, and that the published candidate has its added BUILD_BUG_ON removed. Temporary fentry instrumentation must end before timings, and measured execution, peer results and actual normal-verifier receipts must be reported.

Final read-only follow-up confirmed both repairs: complete per-PID tracing and detach, restored controller/main, paired timing and rollback, superseded old review, no effects/verifier/ dependency and no added BUILD_BUG_ON in the candidate. This was static review only. The working_during_admission_batches entry is a count even though times.csv's second column is named nanoseconds.

## Untimed execution observation, 2026-11-05

The continuation reuses the already model-written `fileattr_fill_flags` proposal.
The additional `vm_stat_account` coding request returned no C definition before
its child was aborted; it earns no proposal, reachability or admission credit.
Its prompt's per-copied-VMA/frequency claims were not supported: `dup_mmap`
copies counters directly and calls the helper for `VM_DONTCOPY` subtraction.
The static ranking draft was unused and discarded rather than made another tool.

The fresh plan reviewer accepts a bounded, untimed execution observation on the
existing metadata workload. Four phases run one real lsattr audit each: A with
its candidate rule, B while A remains selected, A on its original rule, then A
selected again. B is explicitly parked outside its own diagnostic audit; this
pause is not a peer-latency result. Normal workload phases resume afterwards.
No effects checker or `verifier/` module is called, and no production/compiler/
kernel-verifier rule is added.

The observer uses QEMU's existing GDB remote protocol and hardware breakpoint.
It records the actual live JIT address, program ID/BTF identity, raw stop packet,
stopped RIP and instruction bytes. QEMU thread tags are virtual CPU identities;
participant identity comes from the controlled workload phases. Publisher fdinfo
is retained to correlate the selected program with the owner's loaded object.
A stopped RIP at the armed address is an entry observation, not a per-call
counter or a proof that every possible input is correct. A completed no-hit
phase bounds only that audit. Debugger removal precedes ordinary timings.

The review found one protocol bug: detach was initially requested while QEMU
was running. The code now sends native Ctrl-C and consumes its stop reply before
`D`, following [QEMU's all-stop handler](https://gitlab.com/qemu-project/qemu/-/raw/v8.2.2/gdbstub/gdbstub.c).
The register choice follows [QEMU's x86-64 target description](https://raw.githubusercontent.com/qemu/qemu/v8.2.2/gdb-xml/i386-64bit.xml);
packet operations use the [upstream GDB protocol](https://sourceware.org/gdb/current/onlinedocs/gdb.html/Packets.html).
The completed gdb-witness-02 run establishes capability and the bounded observations; see result-review.md.

The first real observer run exposed stale KVM registers: QEMU8.2.2 handle_get_reg reads cached state, whereas handle_read_all_regs calls cpu_synchronize_state. The observer now requests g before p10 and preserves both replies. The affected comparison was rerun in full; gdb-witness-01 earns no entry credit. This repairs the experiment observer without a product check.
