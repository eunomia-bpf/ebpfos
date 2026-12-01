# proto-btf-file-dispatch-20261015-05.tar.gz

Recorded 2026-10-10 from `results/proto-btf-file-dispatch-20261015-05.tar.gz`. Run date 2026-10-15 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/lessons/typed-import-needs-logical-source-prototype.md](../../../docs/lessons/typed-import-needs-logical-source-prototype.md):

> The typed dispatch prototype declares only `struct file;` in its caller and libbpf refuses proto_cursor before verification: local FWD and target STRUCT are different BTF kinds. A nominal opaque STRUCT fixes only that kfunc handle declaration. The BPF caller never accesses file fields; a native acquire kfunc supplies the actual referenced file and the ordinary verifier retains its lifetime checks. This is not a fabricated field layout or a general repair for source objects needing complete records. The refused fifth attempt, admitted later caller and96 separate-native results/288 target refusals are compressed under `results/proto-btf-file-dispatch-20261015-05/` through `-10/`, with source-site and measurement CSVs. Full VFS callers are not admitted by that representation change.

Recorded command/input/tool observations:

- `proto-btf-file-dispatch-20261015-05/compiled/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `proto-btf-file-dispatch-20261015-05/native/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `proto-btf-file-dispatch-20261015-05/module-disassembly.log.gz`: 48e: R_X86_64_PLT32	__stack_chk_fail-0x4
- `proto-btf-file-dispatch-20261015-05/module-disassembly.log.gz`: 60b: R_X86_64_PLT32	__stack_chk_fail-0x4
- `proto-btf-file-dispatch-20261015-05/compiled/kernel.log.gz`: [    1.590564] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `proto-btf-file-dispatch-20261015-05/compiled/kernel.log.gz`: [    1.603681] busybox (68) used greatest stack depth: 13848 bytes left
- `proto-btf-file-dispatch-20261015-05/compiled/kernel.log.gz`: [    1.628030] busybox (74) used greatest stack depth: 13840 bytes left
- `proto-btf-file-dispatch-20261015-05/native/kernel.log.gz`: [    1.532452] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `proto-btf-file-dispatch-20261015-05/native/kernel.log.gz`: [    1.547303] busybox (68) used greatest stack depth: 13848 bytes left
- `proto-btf-file-dispatch-20261015-05/native/kernel.log.gz`: [    1.568791] busybox (75) used greatest stack depth: 13352 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 45 regular files and read 26 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-btf-file-dispatch-20261015-05.tar.gz.001.csv](proto-btf-file-dispatch-20261015-05.tar.gz.001.csv).
