# sc-slot-consumer-20261017

Recorded 2026-10-10 from `results/sc-slot-consumer-20261017`. Run date 2026-10-17 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is sc slot consumer 20261017. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `sc-slot-consumer-20261017/kvm/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `sc-slot-consumer-20261017/native/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `sc-slot-consumer-20261017/image-mixed/linux-final-link.log.gz`: __tpstrtab_bpf_xdp_link_attach_failed	77006	.rodata	985248	27	4917
- `sc-slot-consumer-20261017/image-mixed/linux-final-link.log.gz`: __tpstrtab_mm_vmscan_kswapd_reclaim_fail	77125	.rodata	986352	30	7058
- `sc-slot-consumer-20261017/reservations.json.gz`: functions[0].status=reserved
- `sc-slot-consumer-20261017/reservations.json.gz`: functions[1].status=reserved
- `sc-slot-consumer-20261017/reservations.json.gz`: functions[2].status=reserved
- `sc-slot-consumer-20261017/kvm/control.log.gz`: libbpf: failed to load object '/source-0.o'
- `sc-slot-consumer-20261017/native/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `sc-slot-consumer-20261017/native/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 157 regular files and read 137 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sc-slot-consumer-20261017/kvm/source-0.load-attempts.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sc-slot-consumer-20261017/kvm/native-symbols.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sc-slot-consumer-20261017/native/native.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [sc-slot-consumer-20261017.001.csv](sc-slot-consumer-20261017.001.csv).
