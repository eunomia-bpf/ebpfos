# px3-tlb-immediate-access-20261010-01.tar.gz

Recorded 2026-10-10 from `results/px3-tlb-immediate-access-20261010-01.tar.gz`. Run date 2026-10-10 (name); workstream PX3. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/native-abi/tlb-immediate-access/README.md](../../../experiments/proto/archive/native-abi/tlb-immediate-access/README.md):

> Raw: `results/px3-tlb-immediate-access-20261010-01/` retains compressed module,
> controller, build/native disassembly, serial and kernel log, plus commands
> and summary. This README analyzes the run; its neighboring
> key CSV contains all 48 case records, four mapping records
> and final verdict (53 records, 9,775 bytes). Values are the final samples of
> 128; per-call counters record every outcome and context check. Raw remains
> retained. The module's mappings and pages were restored and released normally.

Recorded command/input/tool observations:

- `px3-tlb-immediate-access-20261010-01/linux-console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `px3-tlb-immediate-access-20261010-01/build.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `px3-tlb-immediate-access-20261010-01/guest-logs.tar.gz:kernel.log`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px3-tlb-immediate-access-20261010-01/linux-summary.txt.gz`: PX3_IMMEDIATE_DONE calls=6144 hard_calls=4608 stale_reads=2047 stale_writes=3071 failures=0
- `px3-tlb-immediate-access-20261010-01/build.log.gz`: 000000000000064f:  R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-tlb-immediate-access-20261010-01/linux-summary.txt.gz`: PX3_IMMEDIATE_MAPPING cpu=0 address=ffffa9eb8003d000 pfn_a=12cc pfn_b=20ef original_pte=80000000012cc163 ro_pte=84000000012cc121 b_pte=80000000020ef163 cr0=80050033 cr4=350ef0 parent_depth=0 mapped=1
- `px3-tlb-immediate-access-20261010-01/linux-summary.txt.gz`: PX3_IMMEDIATE_CASE cpu=0 target=0 flush=0 phase=0 calls=128 errors=0 warm_errors=0 context_changed=0 hard=0 irq_disabled=128 before=0 after=0 warm=1122334455667788 value=1122334455667788 read_status=0 store_status=0 a=5a5a5a5a5a5a5a5a b=8877665544332211 read_a=128 read_b=0 read_faults=0 write_a=128 write_b=0 write_faults=0 stale_reads=0 stale_writes=128
- `px3-tlb-immediate-access-20261010-01/linux-summary.txt.gz`: PX3_IMMEDIATE_CASE cpu=0 target=0 flush=0 phase=1 calls=128 errors=0 warm_errors=0 context_changed=0 hard=0 irq_disabled=128 before=2 after=2 warm=1122334455667788 value=1122334455667788 read_status=0 store_status=0 a=5a5a5a5a5a5a5a5a b=8877665544332211 read_a=128 read_b=0 read_faults=0 write_a=128 write_b=0 write_faults=0 stale_reads=0 stale_writes=128
- `px3-tlb-immediate-access-20261010-01/summary.json`: failures=0
- `px3-tlb-immediate-access-20261010-01/guest-logs.tar.gz:kernel.log`: [    1.719809] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `px3-tlb-immediate-access-20261010-01/guest-logs.tar.gz:kernel.log`: [    1.728656] busybox (69) used greatest stack depth: 13848 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 11 regular files and read 9 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- px3-tlb-immediate-access-20261010-01/measurements.csv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [px3-tlb-immediate-access-20261010-01.tar.gz.001.csv](px3-tlb-immediate-access-20261010-01.tar.gz.001.csv).
