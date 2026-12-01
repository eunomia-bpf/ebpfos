# m2-busybox-slice-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/m2-busybox-slice-20261002.tar.gz`. Run date 2026-10-02 (name); workstream M2; stored allocation 2,289,664 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md):

> The matching Clang/LLVM 18.1.3 image has SHA-256
> `9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`.
> In a real four-vCPU KVM guest, `busybox sh -c 'echo EBPFOS | cat; cat /hello'`
> printed `EBPFOS` and `hello from the initramfs`. The function-graph tracer,
> rooted at `ksys_write`, captured the pipe write from `echo`. All four CPU
> trace buffers reported zero overruns and drops. Raw console and complete
> graph: `results/m2-busybox-slice-20261002/`; reproducible capture:
> `experiments/m2-busybox-set/trace-slice.sh`.

From [experiments/m2-busybox-set/slice.md](../../../experiments/m2-busybox-set/slice.md):

> The matching Clang/LLVM 18.1.3 image has SHA-256
> `9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`.
> In a real four-vCPU KVM guest, `busybox sh -c 'echo EBPFOS | cat; cat /hello'`
> printed `EBPFOS` and `hello from the initramfs`. The function-graph tracer,
> rooted at `ksys_write`, captured the pipe write from `echo`. All four CPU
> trace buffers reported zero overruns and drops. Raw console and complete
> graph: `results/m2-busybox-slice-20261002/`; reproducible capture:
> `experiments/m2-busybox-set/trace-slice.sh`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `m2-busybox-slice-20261002/console.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `m2-busybox-slice-20261002/console.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `m2-busybox-slice-20261002/trace.txt`: # CPU  DURATION                  FUNCTION CALLS

The extract contains 3 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 9 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [m2-busybox-slice-20261002.tar.gz.key-001.csv](m2-busybox-slice-20261002.tar.gz.key-001.csv).
