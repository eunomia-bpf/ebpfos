# kfifo-binding-x86-v6-wide-short-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/kfifo-binding-x86-v6-wide-short-20261002.tar.gz`. Run date 2026-10-02 (name); workstream KFIFO; stored allocation 1,695,744 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/kfifo-lifecycle/DESCRIPTOR-BINDING.md](../../../docs/history/toolchain-before-end-state/kfifo-lifecycle/DESCRIPTOR-BINDING.md):

> The two-byte-element variants make the capacity unit explicit. Original
> Linux `__kfifo_init` takes its `size` argument in **bytes** and divides it
> by `esize` before setting the element mask. An initial experimental call
> with `(size=16, esize=2)` returned mask 7, not 15
> (`results/kfifo-binding-x86-v5-wide-20261002/`); the corrected probe passes
> `(size=32, esize=2)`. With `data[32]`, the generated binding passed 19
> calls and 13 direct map checks in KVM, including nine two-byte writes and
> reads (`results/kfifo-binding-x86-v5-wide3-20261002/`). With `data[16]`
> followed by `guard[16]`, the weaker declaration `--capacity data=16`
> passed generation and stock-verifier loading, but the ninth write set
> `guard[0]=19` (`results/kfifo-binding-x86-v6-wide-short-20261002/`).
> Declaring the actual 32-byte requirement instead rejected this target
> before code generation (`capacity-reject.log` in that directory). The
> original one-byte positive control passed again at
> `results/kfifo-binding-x86-v3-postwide-20261002/`. This bounds the
> capacity check to the real byte contract; it still relies on supplying
> that contract accurately.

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

- `kfifo-binding-x86-v6-wide-short-20261002/summary.txt`: KFIFO_PERSISTENT_STATE_MISMATCH slot=0 expected_in=9 actual_in=9 expected_out=0 actual_out=0 actual_mask=15 actual_esize=2 actual_generation=2 actual_guard=19 expected_byte=3 actual_byte=3
- `kfifo-binding-x86-v6-wide-short-20261002/binding-plan.json`: pointers[0].target_count=16
- `kfifo-binding-x86-v6-wide-short-20261002/summary.txt`: Booting from ROM...
- `kfifo-binding-x86-v6-wide-short-20261002/summary.txt`: qemu_status=3
- `kfifo-binding-x86-v6-wide-short-20261002/summary.txt`: binding_target=data
- `kfifo-binding-x86-v6-wide-short-20261002/summary.txt`: descriptor_source=x86
- `kfifo-binding-x86-v6-wide-short-20261002/summary.txt`: scalar_binding_mode=correct
- `kfifo-binding-x86-v6-wide-short-20261002/summary.txt`: instance_mode=single
- `kfifo-binding-x86-v6-wide-short-20261002/summary.txt`: capacity_mode=checked
- `kfifo-binding-x86-v6-wide-short-20261002/current-layout-summary.txt`: descriptor_size=24 state_size=84 scalars=4 pointers=1
- `kfifo-binding-x86-v6-wide-short-20261002/current-layout/binding-plan.json`: pointers[0].target_count=16
- `kfifo-binding-x86-v6-wide-short-20261002/source-methods.txt`: source_method_result=/workspaces/repository/results/kfifo-lifecycle-persistent16migraterename-20261003

The extract contains 97 observation/field/table rows from 2 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 32 regular files and read 13 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [kfifo-binding-x86-v6-wide-short-20261002.tar.gz.key-001.csv](kfifo-binding-x86-v6-wide-short-20261002.tar.gz.key-001.csv).
