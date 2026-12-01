# m3-restricted-nbd-live-20261001d.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/m3-restricted-nbd-live-20261001d.tar.gz`. Run date 2026-10-01 (name); workstream M3; stored allocation 10,768,384 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/nbd-summary.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/nbd-summary.md):

> The generic native-BTF route generator found NBD's status offset at 44 and
> preserved null_blk's generated route. With the unchanged NBD module loaded,
> the KVM oracle held `/dev/nbd0` open across read/write and `dd` phases,
> checking 4 KiB readback against the in-guest server's storage. The executed
> fault produced `faults=1`, `active=0`, `native=2`, `component=0`. Source
> takeover then produced `native=2`, `component=2`, `softirq_context=2`,
> `faults=0`; switching off raised native completions to 4. The guest exited
> 0. Raw: `results/m3-restricted-nbd-live-20261001d/guest.log`.
> Arena isolation is not used.

Recorded command/input/tool observations:

- `m3-restricted-nbd-live-20261001d/guest.log`: [    0.000000] Linux version 7.1.8-00168-g8d3607b8e544 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #10 SMP PREEMPT_DYNAMIC Thu Oct  1 20:01:18 UTC 2026

Observed results (source statements, including failed attempts):

- `m3-restricted-nbd-live-20261001d/guest.log`: libbpf: BTF loading error: -EINVAL
- `m3-restricted-nbd-live-20261001d/provider-build.log`: context=softirq imports=0 rejected=0
- `m3-restricted-nbd-live-20261001d/route/route.tsv`: 0 data rows; columns: none, 248, 0, 44
- `m3-restricted-nbd-live-20261001d/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1
- `m3-restricted-nbd-live-20261001d/guest.log`: M3_NBD_IO phase=native result=0
- `m3-restricted-nbd-live-20261001d/guest.log`: M3_NBD_IO phase=fault result=0
- `m3-restricted-nbd-live-20261001d/guest.log`: libbpf: Error loading ELF section .BTF.ext: -EINVAL. Ignored and continue.
- `m3-restricted-nbd-live-20261001d/guest.log`: M3_NBD_PASS
- `m3-restricted-nbd-live-20261001d/image-module-build.log`: Kernel: arch/x86/boot/bzImage is ready  (#10)
- `m3-restricted-nbd-live-20261001d/provider/layout.tsv`: 1 data rows; columns: command, size, status_offset, timer_offset
- `m3-restricted-nbd-live-20261001d/provider/capabilities.tsv`: 0 data rows; columns: import, contexts, may_sleep
- `m3-restricted-nbd-live-20261001d/provider/imports-softirq.tsv`: 0 data rows; columns: import, context, status

The extract contains 33 observation/field/table rows from 4 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 55 regular files and read 11 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [m3-restricted-nbd-live-20261001d.tar.gz.key-001.csv](m3-restricted-nbd-live-20261001d.tar.gz.key-001.csv).
