# m3-config-cases-20261001.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/m3-config-cases-20261001.tar.gz`. Run date 2026-10-01 (name); workstream M3; stored allocation 8,675,328 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/virtio-config-live-summary.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/virtio-config-live-summary.md):

> The earlier `control_intr` work route also passed the full native, fault,
> source and rollback KVM oracle after the service API change. Raw provider
> and kernel build: `results/m3-config-provider-20261001/`; source-decision
> test: `results/m3-config-cases-20261001/guest.log`; live config guest and
> QMP output: `results/m3-config-live-attempt-20261001/`; control regression:
> `results/m3-control-regression-20261001/guest.log`.

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/virtio-config-provider-summary.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/virtio-config-provider-summary.md):

> The private-image adapter maps the source's `queue_work_on` call to a
> work-schedule intent. The source's multiport test remains in the emitted
> 12-instruction BPF program. LLVM 18.1.3 and the BPF backend emitted a
> non-sleepable raw tracepoint program with zero unresolved imports; the IRQ
> context filter rejected zero. In a real two-vCPU KVM guest, the stock Linux
> verifier loaded it. `BPF_PROG_TEST_RUN` returned intent `1` with feature bits
> `0` and intent `0` with multiport bit `2`, both with `error=0`. Raw build:
> `results/m3-config-provider-20261001/`; KVM:
> `results/m3-config-cases-20261001/guest.log`.

Recorded command/input/tool observations:

- `m3-config-cases-20261001/guest.log`: [    0.000000] Linux version 7.1.8-00188-g87dbe0a524a5-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT_DYNAMIC Thu Oct  1 22:31:18 UTC 2026

Observed results (source statements, including failed attempts):

- `m3-config-cases-20261001/guest.log`: libbpf: BTF loading error: -EINVAL
- `m3-config-cases-20261001/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1
- `m3-config-cases-20261001/guest.log`: libbpf: Error loading ELF section .BTF.ext: -EINVAL. Ignored and continue.
- `m3-config-cases-20261001/guest.log`: libbpf: Error loading .BTF into kernel: -EINVAL. BTF is optional, ignoring.
- `m3-config-cases-20261001/guest.log`: M3_CONFIG_CASE features=0 error=0 intent=1
- `m3-config-cases-20261001/guest.log`: M3_CONFIG_CASE features=2 error=0 intent=0
- `m3-config-cases-20261001/guest.log`: M3_CONFIG_CASES_PASS

The extract contains 13 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 10 regular files and read 2 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [m3-config-cases-20261001.tar.gz.key-001.csv](m3-config-cases-20261001.tar.gz.key-001.csv).
