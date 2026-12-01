# m2-write-pilots-20261006.tar.gz

Recorded 2026-10-10 from `results/m2-write-pilots-20261006.tar.gz`. Run date 2026-10-06 (name); workstream M2; stored allocation 46,129,152 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/m2-busybox-native-route-measurements.md](../../../docs/history/m2-busybox-native-route-measurements.md):

> **Scalar-field pilot complete:** design, report:2 emitted, admissions0→2, running0→2;4+42=46 compiled calls,zero fallback,equal BusyBox output,divergence−1 in four-vCPU KVM. No/wrong-width grants reject both. Existing L1; explicit reviewed pilot authority, not automatic ownership. Globals/per-CPU writes unproven. Raw `results/m2-write-pilots-20261006.tar.gz` (666 files /46,121,450 bytes, all archive payloads compared before scratch retirement).

Recorded command/input/tool observations:

- `m2-write-pilots-20261006/composed/guest-wire.log`: Booting from ROM...
Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56754d4f54-nzt58) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Tue Oct  6 22:55:39 UTC 2026
- `m2-write-pilots-20261006/composed/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56754d4f54-nzt58) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Tue Oct  6 22:55:39 UTC 2026
- `m2-write-pilots-20261006/exact-before-context/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56754d4f54-nzt58) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Tue Oct  6 22:55:39 UTC 2026

Observed results (source statements, including failed attempts):

- `m2-write-pilots-20261006/authority-bootstrap/whole-0.log`: indirect_candidates	__traceiter_x86_fpu_xstate_check_failed	263	388	type
- `m2-write-pilots-20261006/authority-bootstrap/whole-0.log`: indirect_candidates	__do_trace_x86_fpu_xstate_check_failed	277	740	static:__SCK__tp_func_x86_fpu_xstate_check_failed:type
- `m2-write-pilots-20261006/12113-entry.json`: vm_stat_account.arguments[0]=ptr
- `m2-write-pilots-20261006/12113-entry.json`: vm_stat_account.arguments[1]=i64
- `m2-write-pilots-20261006/12113-entry.json`: vm_stat_account.arguments[2]=i64
- `m2-write-pilots-20261006.tar.gz:artifact-counts`: member_bytes=231797073
- `m2-write-pilots-20261006.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=4
- `m2-write-pilots-20261006.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=18

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 666 regular files and read 373 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- m2-write-pilots-20261006/exact-before-context/fields/12113.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-write-pilots-20261006/exact-before-context/fields/13066.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-write-pilots-20261006/exact-fields/12113.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-write-pilots-20261006/exact-fields/13066.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-write-pilots-20261006/paired/composed/fields/12113.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-write-pilots-20261006/paired/composed/fields/13066.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-write-pilots-20261006/paired/exact/fields/12113.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-write-pilots-20261006/paired/exact/fields/13066.tsv: no unambiguous named header; cells retained by position, column meanings need review

26 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m2-write-pilots-20261006.tar.gz.001.csv](m2-write-pilots-20261006.tar.gz.001.csv), [m2-write-pilots-20261006.tar.gz.002.csv](m2-write-pilots-20261006.tar.gz.002.csv), [m2-write-pilots-20261006.tar.gz.003.csv](m2-write-pilots-20261006.tar.gz.003.csv), [m2-write-pilots-20261006.tar.gz.004.csv](m2-write-pilots-20261006.tar.gz.004.csv).
