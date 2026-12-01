# px3-remote-tlb-completion-20261010-02.tar.gz

Recorded 2026-10-10 from `results/px3-remote-tlb-completion-20261010-02.tar.gz`. Run date 2026-10-10 (name); workstream PX3. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/native-abi/remote-tlb-completion/README.md](../../../experiments/proto/archive/native-abi/remote-tlb-completion/README.md):

> Raw: `results/px3-remote-tlb-completion-20261010-01/` (first setup) and
> `results/px3-remote-tlb-completion-20261010-02/` (final setup). This README
> analyzes both; measurements.csv commits their 16 records
> (4,326 bytes), including six CPU/count cells, mapping metadata and verdict per
> run. Empty early-probe fields in the first run mean unmeasured. Counters cover
> all trials; word/PTE values are final samples. Raw retains compressed module,
> controller, native disassembly/build and guest logs, commands and summaries;
> the first setup's sources are additionally archived as `source.tar.gz`.

Recorded command/input/tool observations:

- `px3-remote-tlb-completion-20261010-02/linux-console.log.gz`: Booting from ROM...[    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `px3-remote-tlb-completion-20261010-02/build.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `px3-remote-tlb-completion-20261010-02/guest-logs.tar.gz:kernel.log`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px3-remote-tlb-completion-20261010-02/linux-summary.txt.gz`: PX3_REMOTE_DONE calls=384 pairs=1152 stale_reads=0 stale_writes=0 early_stale_reads=383 early_stale_writes=383 failures=0
- `px3-remote-tlb-completion-20261010-02/build.log.gz`: 0000000000000df6:  R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-remote-tlb-completion-20261010-02/linux-summary.txt.gz`: PX3_REMOTE_MAPPING address=ffff9ebd40045000 pfn_a=221d pfn_b=221e original_pte=800000000221d163 b_pte=800000000221e163 carrier_error=0
- `px3-remote-tlb-completion-20261010-02/linux-summary.txt.gz`: PX3_REMOTE_CASE cpu=1 phase=0 calls=64 queued=64 pending_returns=64 callbacks=64 callback_unlocked=64 callback_pending=64 callback_hard=64 callback_irq_disabled=64 callback_context_changed=0 warm_errors=0 pre_ack_errors=0 pre_read_a=0 pre_read_b=64 pre_write_a=0 pre_write_b=64 post_read_errors=0 post_write_errors=0 context_changed=0 errors=0 timeouts=0 early_read_a=64 early_read_b=0 early_write_a=64 early_write_b=0 early_value=1122334455667788 early_a=5a5a5a5a5a5a5a5a early_b=8877665544332211 before=0 after=0 warm=1122334455667788 pre_value=8877665544332211 post_value=3c3c3c3c3c3c3c3c pre_a=5a5a5a5a5a5a5a5a pre_b=3c3c3c3c3c3c3c3c po
- `px3-remote-tlb-completion-20261010-02/linux-summary.txt.gz`: PX3_REMOTE_CASE cpu=1 phase=1 calls=64 queued=64 pending_returns=64 callbacks=64 callback_unlocked=64 callback_pending=64 callback_hard=64 callback_irq_disabled=64 callback_context_changed=0 warm_errors=0 pre_ack_errors=0 pre_read_a=0 pre_read_b=64 pre_write_a=0 pre_write_b=64 post_read_errors=0 post_write_errors=0 context_changed=0 errors=0 timeouts=0 early_read_a=64 early_read_b=0 early_write_a=64 early_write_b=0 early_value=1122334455667788 early_a=5a5a5a5a5a5a5a5a early_b=8877665544332211 before=2 after=2 warm=1122334455667788 pre_value=8877665544332211 post_value=3c3c3c3c3c3c3c3c pre_a=5a5a5a5a5a5a5a5a pre_b=3c3c3c3c3c3c3c3c po
- `px3-remote-tlb-completion-20261010-02/guest-logs.tar.gz:kernel.log`: [    1.157447] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `px3-remote-tlb-completion-20261010-02/guest-logs.tar.gz:kernel.log`: [    1.172233] busybox (67) used greatest stack depth: 13848 bytes left
- `px3-remote-tlb-completion-20261010-02/guest-logs.tar.gz:kernel.log`: [    1.297017] busybox (72) used greatest stack depth: 13480 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 11 regular files and read 9 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- px3-remote-tlb-completion-20261010-02/measurements.csv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [px3-remote-tlb-completion-20261010-02.tar.gz.001.csv](px3-remote-tlb-completion-20261010-02.tar.gz.001.csv).
