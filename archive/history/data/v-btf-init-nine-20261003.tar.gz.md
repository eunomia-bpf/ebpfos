# v-btf-init-nine-20261003.tar.gz

Recorded 2026-10-10 from `results/v-btf-init-nine-20261003.tar.gz`. Run date 2026-10-03 (name); workstream V; stored allocation 4,112,384 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> A splitter trial marked function addresses in copied global initializers as
> typed `.ksyms` declarations. All nine selected functions compiled in the
> real KVM trial at `results/v-btf-init-nine-20261003/`; one passed the stock
> verifier, the same one (`__hrtimer_setup`) already admitted in the full
> baseline. `kick_process` moved from missing BTF for
> `native_smp_send_reschedule` to missing BTF for a `__SCT__` static-call
> symbol; **admissions moved 1/9 to 1/9, a gain of zero**. The other seven
> non-static-call first failures persisted. For example, the sliced IR has a
> typed `.ksyms` declaration for `no_open`, but LLVM emits its address only as
> an `R_BPF_64_ABS64` relocation in `.data.rel.ro` and emits no BTF FUNC for
> that declaration. This libbpf loader collects program relocations for
> instructions and does not resolve a native function address embedded in a
> normal data-map initializer. Producing BTF metadata alone would leave that
> table field unbound. The trial splitter change was discarded: a generic fix
> must preserve the table's live native-function identities through a valid
> component binding. `phys_base` is mutable native data and needs a separate
> value-preserving import. No verifier rule or limit was changed.

Recorded command/input/tool observations:

- `v-btf-init-nine-20261003/guests/0/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026

Observed results (source statements, including failed attempts):

- `v-btf-init-nine-20261003/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `v-btf-init-nine-20261003/guests/0/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `v-btf-init-nine-20261003/whole-forms.tsv`: counts.kind.module_asm=15527
- `v-btf-init-nine-20261003/whole-forms.tsv`: counts.kind.asm=32516
- `v-btf-init-nine-20261003/whole-forms.tsv`: counts.kind.intrinsic=4613
- `v-btf-init-nine-20261003/machine-table.tsv`: counts.call_kind.call=563
- `v-btf-init-nine-20261003/machine-table.tsv`: counts.call_kind.callbr=11
- `v-btf-init-nine-20261003/machine-table.tsv`: counts.call_kind.module=384

The extract contains 13,262 observation/field/table rows from 8 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 204 regular files and read 171 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

CSV extracts: [v-btf-init-nine-20261003.tar.gz.001.csv](v-btf-init-nine-20261003.tar.gz.001.csv), [v-btf-init-nine-20261003.tar.gz.002.csv](v-btf-init-nine-20261003.tar.gz.002.csv).
