# m3-vq-control-load-20261001b.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/m3-vq-control-load-20261001b.tar.gz`. Run date 2026-10-01 (name); workstream M3; stored allocation 8,675,328 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/virtio-control-live-summary.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/virtio-control-live-summary.md):

> Raw provider and kernel build: `results/m3-vq-control-20261001/`;
> stock-verifier load: `results/m3-vq-control-load-20261001b/guest.log`;
> live guest and host QMP output: `results/m3-vq-control-live-20261001/`.

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/virtio-control-provider-summary.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/virtio-control-provider-summary.md):

> The callback has no branch: it always schedules that work. Ordinary LLVM
> optimization therefore reduced the provider to six BPF instructions that
> return the one valid intent. The IRQ import filter reported zero imports and
> zero rejections. In a real two-vCPU KVM guest, the stock Linux verifier
> loaded the non-sleepable program (`fd=3`, one program). Raw build and filter:
> `results/m3-vq-control-20261001/provider/`; KVM load:
> `results/m3-vq-control-load-20261001b/guest.log`. The first KVM load attempt
> exited before the serial pass marker was flushed; its raw log remains at
> `results/m3-vq-control-load-20261001/guest.log`.

Recorded command/input/tool observations:

- `m3-vq-control-load-20261001b/guest.log`: [    0.000000] Linux version 7.1.8-00180-g2755084b08c5-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #18 SMP PREEMPT_DYNAMIC Thu Oct  1 21:28:54 UTC 2026

Observed results (source statements, including failed attempts):

- `m3-vq-control-load-20261001b/guest.log`: libbpf: BTF loading error: -EINVAL
- `m3-vq-control-load-20261001b/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1
- `m3-vq-control-load-20261001b/guest.log`: libbpf: Error loading ELF section .BTF.ext: -EINVAL. Ignored and continue.
- `m3-vq-control-load-20261001b/guest.log`: libbpf: Error loading .BTF into kernel: -EINVAL. BTF is optional, ignoring.
- `m3-vq-control-load-20261001b/guest.log`: M3_RESTRICTED_LOAD_PASS programs=1

The extract contains 6 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 10 regular files and read 2 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [m3-vq-control-load-20261001b.tar.gz.key-001.csv](m3-vq-control-load-20261001b.tar.gz.key-001.csv).
