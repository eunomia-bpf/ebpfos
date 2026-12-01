# p-native-direct-cost-20261015

Recorded 2026-10-10 from `results/p-native-direct-cost-20261015`. Run date 2026-10-15 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/native-direct-cost-20261015.md](../../../experiments/p-asm-files/native-direct-cost-20261015.md):

> Calls, timings, samples, controls. Compressed raw: `results/p-native-direct-cost-20261015/` (three guests, build receipts, `step-inputs.tar.gz`). P owns native ABI/bindings; SC keeps checked dispatch.

Recorded command/input/tool observations:

- `p-native-direct-cost-20261015/direct-native-cost-component/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `p-native-direct-cost-20261015/direct-native-cost/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `p-native-direct-cost-20261015/direct-native-cost-readback/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `p-native-direct-cost-20261015/driver-build.json.gz`: /workspaces/repository/tools/componentizer/native_set/call_cost.cpp:11:6: error: no matching function for call to 'libbpf_register_prog_handler'
- `p-native-direct-cost-20261015/direct-native-cost/sched_clock.txt.gz`: libbpf: prog 'boundary_cost': BPF program load failed: -EACCES
- `p-native-direct-cost-20261015/driver-build.json.gz`: 1 error generated.
- `p-native-direct-cost-20261015/direct-native-cost-component.serial.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 2834303 (timeout)
- `p-native-direct-cost-20261015/direct-native-cost/get_random_u64.txt.gz`: libbpf: failed to load object '/get_random_u64.o'
- `p-native-direct-cost-20261015/direct-native-cost-readback/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `p-native-direct-cost-20261015/direct-native-cost-readback/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 103 regular files and read 60 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- p-native-direct-cost-20261015/driver-build.json.gz: JSON parsing failed; preserved diagnostic lines only
- p-native-direct-cost-20261015/direct-native-cost-component/sched_clock.timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- p-native-direct-cost-20261015/direct-native-cost-component/get_random_u64.timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- p-native-direct-cost-20261015/direct-native-cost-component/ktime_get.timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- p-native-direct-cost-20261015/direct-native-cost-readback/sched_clock.timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- p-native-direct-cost-20261015/direct-native-cost-readback/get_random_u64.timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- p-native-direct-cost-20261015/direct-native-cost-readback/ktime_get.timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [p-native-direct-cost-20261015.001.csv](p-native-direct-cost-20261015.001.csv).
