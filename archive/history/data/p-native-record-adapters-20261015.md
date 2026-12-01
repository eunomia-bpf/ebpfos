# p-native-record-adapters-20261015

Recorded 2026-10-10 from `results/p-native-record-adapters-20261015`. Run date 2026-10-15 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/native-record-adapters-20261015.md](../../../experiments/p-asm-files/native-record-adapters-20261015.md):

> Raw: `results/p-native-record-adapters-20261015/`, compressed tools/sources,
> whole-boundary generated C/IR, actual KVM serial/verifier outputs and failed attempts.
> The caller compiler/image are unchanged. Latest WK regressions have no P owner.

Recorded command/input/tool observations:

- `p-native-record-adapters-20261015/record-adapter-family/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `p-native-record-adapters-20261015/typed-carrier-local-id/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `p-native-record-adapters-20261015/typed-carrier/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `p-native-record-adapters-20261015/family.json.gz`: mismatches=0
- `p-native-record-adapters-20261015/typed-carrier-local-id/load.txt.gz`: libbpf: prog 'typed_carrier': BPF program load failed: -EINVAL
- `p-native-record-adapters-20261015/typed-carrier.guest.json.gz`: elapsed_seconds=8.034919529221952
- `p-native-record-adapters-20261015/record-adapter-family.guest.json.gz`: elapsed_seconds=8.069639476947486
- `p-native-record-adapters-20261015/typed-carrier-local-id.serial.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 2741786 (timeout)
- `p-native-record-adapters-20261015/typed-carrier/load.txt.gz`: /typed-carrier.o FAIL rc=-22 stage=load executed=false
- `p-native-record-adapters-20261015/record-adapter-family-final/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `p-native-record-adapters-20261015/record-adapter-family-final/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 47 regular files and read 28 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-native-record-adapters-20261015.001.csv](p-native-record-adapters-20261015.001.csv).
