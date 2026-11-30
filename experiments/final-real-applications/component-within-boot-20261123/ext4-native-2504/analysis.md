# Native callback release observations, job 2504

Question: which same-boot private callback address reaches the kernel release path after replacement and rollback?

Setup: frozen c6426300d8 Native image, immutable Native2470 package, 2 GiB/four vCPUs on CPUs0–3. Eleven 30-second segments, ten policy updates, HTTP/Redis-AOF, PostgreSQL c16/j4 and libbpf compilation. Existing tracefs release probes and JIT/BTF inventories provide an untimed diagnostic. No image, kernel, loader or component recompilation occurred.

| Observation | Result |
|---|---:|
| Completed segments / successful updates | 11 / 10 |
| Trusted programs / normally verified programs | 842 / 0 |
| Entries published / restored | 800 / 800 |
| Operation maps published / restored | 36 / 36 |
| Redis checked / mismatches / client errors | 8000 / 0 / 0 |
| Successful builds / ELF and validation errors | 44 / 0 |
| Loader, build-loop, pgbench, pg_amcheck statuses | all0 |
| Enabled probes / probe errors | 10 / 0 |
| Kernel panic / Oops observed | 0 / 0 |
| Frozen CC / LD / AR | 0 / 0 / 0 |

The shared trace decoder records894 prog_free,15943 jit_free,38 entry_release,38 entry_free and36 code_put events. There are164 live/rollback private-function metadata records and84 address joins. Raw serial, guest archive, transactions, application workers, every segment and host context are retained beside this report. Host reader2505 completed0, with no requested attachment missing. Each CSV is under1MB.

Same-boot BPF_PROG_INFO/BTF metadata assigns private ext4_end_io_rsv_work at0xffffffffa056a000 (length4096) to program158/ext4_alloc_inode. On CPU1 at937.279393s, io_thd_2/PID105 enters bpf_prog_free for root address0xffffffffa0048988. At937.279412s, kworker/1:46/PID6094 enters bpf_jit_free for that root; at937.279505s it enters bpf_jit_free with program pointer0xffffc90005b61000 and callback address0xffffffffa056a000. The callback event is serial line44121; native-release-address-joins.csv preserves source lines, clocks, task/CPU and exact pointers. The program pointer passed to cleanup is a subprogram kernel pointer, not an observed numeric BPF program ID; metadata_program_id labels the independent inventory join.

These are function-entry observations, not a return probe proving physical page reclamation. The trace lacks per-CPU loss accounting and an entry-set-to-program ownership journal. This boot did not panic and has no witness of this callback executing after the cleanup event. The same numerical address in historical2472 belongs to a different boot. No complete causal release chain, universal safety result or repair of2472 is claimed. Diagnostic overhead also excludes performance conclusions; all segment ratios remain in the raw export.

Conclusion: actual private callback ownership and cleanup-address observations are now joined within one boot. The remaining step is the existing kept-inode/post-loader write witness with constructor/workqueue observations, without retaining BPF program FDs. Two callback-probe writers found during integration shared the unsupported FileIO append seek; the common raw-fd writer now covers release and callback probes. Its actual witness outcome remains pending.
