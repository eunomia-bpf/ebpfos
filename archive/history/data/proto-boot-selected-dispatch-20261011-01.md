# proto-boot-selected-dispatch-20261011-01

Recorded 2026-10-10 from `results/proto-boot-selected-dispatch-20261011-01`. Run date 2026-10-11 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/lessons/wrapped-checksum-return-oracle.md](../../../docs/lessons/wrapped-checksum-return-oracle.md):

> The fixed-selector dispatch prototype
> retains `results/proto-boot-selected-dispatch-20261011-01/`: XOR with constants
> 1–8 gives the same aggregate result over inputs 0–4095 for every target.
> Every native/JIT sum comparison passes, but it cannot detect choosing another
> target. The `-02` retry uses repeated-byte constants, still one XOR per target,
> and checks eight distinct target sums before reporting its 1,085 timed pairs.
> Both executions remain separate; only the corrected run supplies reported
> timings. A batch checksum can lose distinguishing behavior even without integer
> overflow. This is a fixture observation, with no measured wrong-target compiler
> execution and no verifier or product change.

Recorded command/input/tool observations:

- `proto-boot-selected-dispatch-20261011-01/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-boot-selected-dispatch-20261011-01/compiled/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `proto-boot-selected-dispatch-20261011-01/native/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `proto-boot-selected-dispatch-20261011-01/native-disassembly.log.gz`: 401380:	e8 6b 21 23 00       	call   6334f0 <__stack_chk_fail>
- `proto-boot-selected-dispatch-20261011-01/native-disassembly.log.gz`: 401385:	e8 66 21 23 00       	call   6334f0 <__stack_chk_fail>
- `proto-boot-selected-dispatch-20261011-01/native-disassembly.log.gz`: 40138a:	e8 61 21 23 00       	call   6334f0 <__stack_chk_fail>
- `proto-boot-selected-dispatch-20261011-01/compiled/kernel.log.gz`: [    1.344217] busybox (70) used greatest stack depth: 12848 bytes left
- `proto-boot-selected-dispatch-20261011-01/native/kernel.log.gz`: [    1.630218] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `proto-boot-selected-dispatch-20261011-01/native/kernel.log.gz`: [    1.647182] busybox (68) used greatest stack depth: 13840 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 51 regular files and read 20 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-boot-selected-dispatch-20261011-01/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-boot-selected-dispatch-20261011-01/native/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-boot-selected-dispatch-20261011-01.001.csv](proto-boot-selected-dispatch-20261011-01.001.csv).
