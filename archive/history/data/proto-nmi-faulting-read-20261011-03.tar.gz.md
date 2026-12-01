# proto-nmi-faulting-read-20261011-03.tar.gz

Recorded 2026-10-10 from `results/proto-nmi-faulting-read-20261011-03.tar.gz`. Run date 2026-10-11 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/native-abi/nmi-faulting-read/analysis.md](../../../experiments/proto/archive/native-abi/nmi-faulting-read/analysis.md):

> Final raw: `results/proto-nmi-faulting-read-20261011-03/`. Native, typed and
> helper programs boot separately on the same existing Linux #63 image with KVM,
> four vCPUs and 1 GiB RAM. Each mode has forty CPU/address cases, 64 NMIs per
> case. summary.csv totals 2,560 calls per reader; cases.csv
> retains all final cases and both earlier native runs. No isolated timing was
> measured. This small fixture answers an execution-context question, not source
> coverage, whole-image admission or a compiler performance comparison.

Recorded command/input/tool observations:

- `proto-nmi-faulting-read-20261011-03/bpf-compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-nmi-faulting-read-20261011-03/helper/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `proto-nmi-faulting-read-20261011-03/typed/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `proto-nmi-faulting-read-20261011-03/native-disassembly.log.gz`: 329: R_X86_64_PLT32	__stack_chk_fail-0x4
- `proto-nmi-faulting-read-20261011-03/native-disassembly.log.gz`: 427: R_X86_64_PLT32	__stack_chk_fail-0x4
- `proto-nmi-faulting-read-20261011-03/helper/cases.csv.gz`: outcomes[0].status=0
- `proto-nmi-faulting-read-20261011-03/helper/cases.csv.gz`: outcomes[1].status=0
- `proto-nmi-faulting-read-20261011-03/helper/cases.csv.gz`: outcomes[2].status=-14
- `proto-nmi-faulting-read-20261011-03/native/kernel.log.gz`: [    1.618227] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `proto-nmi-faulting-read-20261011-03/native/kernel.log.gz`: [    1.627565] busybox (68) used greatest stack depth: 13848 bytes left
- `proto-nmi-faulting-read-20261011-03/native/kernel.log.gz`: [    1.667342] busybox (73) used greatest stack depth: 13800 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 90 regular files and read 54 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-nmi-faulting-read-20261011-03/helper/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-nmi-faulting-read-20261011-03/helper/completion.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-nmi-faulting-read-20261011-03/helper/program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-nmi-faulting-read-20261011-03/typed/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-nmi-faulting-read-20261011-03/typed/completion.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-nmi-faulting-read-20261011-03/typed/program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-nmi-faulting-read-20261011-03/native/completion.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-nmi-faulting-read-20261011-03.tar.gz.001.csv](proto-nmi-faulting-read-20261011-03.tar.gz.001.csv).
