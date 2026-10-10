# r-void-refinement-20261003.tar.gz

Recorded 2026-10-10 from `results/r-void-refinement-20261003.tar.gz`. Run date 2026-10-03 (name); lane R; stored allocation 8,192 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/composed-canonical.md](../../../docs/history/runtime-before-end-state/composed-canonical.md):

> The four-vCPU, 3-GiB KVM guest produced `EBPFOS\nhello from the initramfs\n`
> on both native and substituted paths, with `first_divergence=-1`. All 21
> selected providers admitted, 19 received compiled calls, and there were
> **398 compiled calls**, zero fallbacks, and zero trace drops or overruns.
> `should_flush_tlb` contributed two compiled calls. Raw:
> `results/r-void-refinement-20261003/twentyone/console.log`.

Recorded command/input/tool observations:

- `r-void-refinement-20261003/twentyone/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #7 SMP PREEMPT Sat Oct  3 23:10:25 UTC 2026

Observed results (source statements, including failed attempts):

- `r-void-refinement-20261003/twentyone/console.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `r-void-refinement-20261003/twentyone/console.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `r-void-refinement-20261003/twentyone/console.log`: libbpf: BTF loading error: -22
- `r-void-refinement-20261003/twentyone/console.log`: [27] VAR dummy_ksym type_id=0 linkage=1 Invalid type_id
- `r-void-refinement-20261003/twentyone/console.log`: COMPOSED_RESULT selected=21 substituted=21 exercised=19 compiled_calls=398 trace_calls=44730 native_trace_calls=38941 share=0.008898 first_divergence=-1
- `r-void-refinement-20261003/twentyone/guest-result.txt`: done_second=6

The extract contains 29 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 3 regular files and read 2 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

CSV extracts: [r-void-refinement-20261003.tar.gz.001.csv](r-void-refinement-20261003.tar.gz.001.csv).
