# kfifo-ir-capacity-dynamic-full-wrap-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/kfifo-ir-capacity-dynamic-full-wrap-20261002.tar.gz`. Run date 2026-10-02 (name); workstream KFIFO; stored allocation 1,646,592 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/kfifo-lifecycle/IR-CAPACITY.md](../../../docs/history/toolchain-before-end-state/kfifo-lifecycle/IR-CAPACITY.md):

> ```sh
> sh experiments/kfifo-ir-capacity/run.sh \
>   results/kfifo-binding-x86-v5-wide3-20261002 \
>   results/kfifo-binding-x86-v6-wide-short-20261002 \
>   results/kfifo-ir-capacity-<run>
> sh experiments/kfifo-ir-capacity/run-dynamic-kvm.sh \
>   .build/kernel-x86_64 \
>   results/kfifo-lifecycle-persistent16migraterename-20261003 \
>   results/kfifo-binding-x86-v5-wide3-20261002 \
>   results/kfifo-ir-capacity-dynamic-kvm-<run>
> sh experiments/kfifo-ir-capacity/run-dynamic-kvm.sh \
>   .build/kernel-x86_64 \
>   results/kfifo-lifecycle-persistent16migraterename-20261003 \
>   results/kfifo-binding-x86-v5-wide3-20261002 \
>   results/kfifo-ir-capacity-dynamic-generated-<run> generated
> sh experiments/kfifo-ir-capacity/run-dynamic-lifecycle-kvm.sh \
>   .build/kernel-x86_64 \
>   results/kfifo-lifecycle-persistent16migraterename-20261003 \
>   results/kfifo-binding-x86-v5-wide3-20261002 \
>   results/kfifo-ir-capacity-dynamic-lifecycle-<run>
> sh experiments/kfifo-ir-capacity/run-dynamic-lifecycle-kvm.sh \
>   .build/kernel-x86_64 \
>   results/kfifo-lifecycle-persistent16migraterename-20261003 \
>   results/kfifo-binding-x86-v5-wide3-20261002 \
>   results/kfifo-ir-capacity-dynamic-layout-v2-<run> v2
> sh experiments/kfifo-ir-capacity/run-dynamic-migrate-kvm.sh \
>   .build/kernel-x86_64 \
>   results/kfifo-ir-capacity-dynamic-full-wrap-20261002 \
>   results/kfifo-ir-capacity-dynamic-migrate-<run> correct
> sh experiments/kfifo-ir-capacity/run-dynamic-migrate-kvm.sh \
>   .build/kernel-x86_64 \
>   results/kfifo-ir-capacity-dynamic-full-wrap-20261002 \
>   results/kfifo-ir-capacity-dynamic-migrate-swap-<run> swap
> sh experiments/kfifo-ir-capacity/run-dynamic-migrate-kvm.sh \
>   .build/kernel-x86_64 \
>   results/kfifo-ir-capacity-dynamic-full-wrap-20261002 \
>   results/kfifo-ir-capacity-layout-migrate-<run> layout \
>   results/kfifo-ir-capacity-dynamic-layout-v2-20261002
> sh experiments/kfifo-ir-capacity/run-variable-esize.sh \
>   results/kfifo-binding-x86-v5-wide3-20261002 \
>   results/kfifo-ir-capacity-variable-esize-<run>
> sh experiments/kfifo-ir-capacity/run-variable-esize-kvm.sh \
>   .build/kernel-x86_64 \
>   results/kfifo-lifecycle-persistent16migraterename-20261003 \
>   results/kfifo-binding-x86-v5-wide3-20261002 \
>   results/kfifo-ir-capacity-variable-esize-kvm-<run>
> sh experiments/kfifo-ir-capacity/run-variable-esize-kvm.sh \
>   .build/kernel-x86_64 \
>   results/kfifo-lifecycle-persistent16migraterename-20261003 \
>   results/kfifo-binding-x86-v5-wide3-20261002 \
>   results/kfifo-ir-capacity-variable-esize-init-<run> init
> sh experiments/kfifo-ir-capacity/run-variable-esize-kvm.sh \
>   .build/kernel-x86_64 \
>   results/kfifo-lifecycle-persistent16migraterename-20261003 \
>   results/kfifo-binding-x86-v5-wide3-20261002 \
>   results/kfifo-ir-capacity-variable-esize-init-in-<run> init_in
> sh experiments/kfifo-ir-capacity/run-variable-esize-kvm.sh \
>   .build/kernel-x86_64 \
>   results/kfifo-lifecycle-persistent16migraterename-20261003 \
>   results/kfifo-binding-x86-v5-wide3-20261002 \
>   results/kfifo-ir-capacity-variable-esize-init-out-<run> init_out
> sh experiments/kfifo-ir-capacity/run-variable-esize-kvm.sh \
>   .build/kernel-x86_64 \
>   results/kfifo-lifecycle-persistent16migraterename-20261003 \
>   results/kfifo-binding-x86-v5-wide3-20261002 \
>   results/kfifo-ir-capacity-variable-esize-specialized-<run> specialized
> ```

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `kfifo-ir-capacity-dynamic-full-wrap-20261002/sources.txt`: source_method_result=/workspaces/repository/results/kfifo-lifecycle-persistent16migraterename-20261003
- `kfifo-ir-capacity-dynamic-full-wrap-20261002/sources.txt`: x86_descriptor_result=/workspaces/repository/results/kfifo-binding-x86-v5-wide3-20261002
- `kfifo-ir-capacity-dynamic-full-wrap-20261002/summary.txt`: Booting from ROM...
- `kfifo-ir-capacity-dynamic-full-wrap-20261002/summary.txt`: KFIFO_DYNAMIC_LIFECYCLE_EXEC_PASS methods=3 sizes=2 calls=58 map_checks=58 full_empty_wrap=2
- `kfifo-ir-capacity-dynamic-full-wrap-20261002/summary.txt`: qemu_status=1
- `kfifo-ir-capacity-dynamic-full-wrap-20261002/console.log`: KFIFO_DYNAMIC_LIFECYCLE_EXEC_PASS methods=3 sizes=2 calls=58 map_checks=58 full_empty_wrap=2
- `kfifo-ir-capacity-dynamic-full-wrap-20261002/checked/binding-plan.json`: pointers[0].target_count=32
- `kfifo-ir-capacity-dynamic-full-wrap-20261002/unbound/binding-plan.json`: pointers[0].target_count=32

The extract contains 93 observation/field/table rows from 4 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 32 regular files and read 12 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [kfifo-ir-capacity-dynamic-full-wrap-20261002.tar.gz.key-001.csv](kfifo-ir-capacity-dynamic-full-wrap-20261002.tar.gz.key-001.csv).
