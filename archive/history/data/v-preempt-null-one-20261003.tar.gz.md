# v-preempt-null-one-20261003.tar.gz

Recorded 2026-10-10 from `results/v-preempt-null-one-20261003.tar.gz`. Run date 2026-10-03 (name); workstream V; stored allocation 4,075,520 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> The machine-import pass turns an indexed per-CPU address into helper 153 and
> adds a null branch before using the pointer. That compiler-generated branch
> returned immediately even when a source `preempt_disable()` had executed.
> For `set_next_task_idle`, the stock verifier reported `BPF_EXIT instruction in
> main prog cannot be used inside bpf_preempt_disable-ed region` on that edge.
> The generic rule now computes the matched preemption depth through the source
> control-flow graph. If every path to the generated branch has the same known
> depth, the null edge calls `bpf_preempt_enable()` that many times before
> returning. Ambiguous depths retain the old output; valid helper results still
> follow the source path. The one-function KVM trial is in
> `results/v-preempt-null-one-20261003/`.

Recorded command/input/tool observations:

- `v-preempt-null-one-20261003/guests/0/guest.log`: Booting from ROM...Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026
- `v-preempt-null-one-20261003/work/4748/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/v-preempt-null-one-20261003/work/4748/optimized.bc -o /workspaces/repository/results/v-preempt-null-one-20261003/objects/4748.o

Observed results (source statements, including failed attempts):

- `v-preempt-null-one-20261003/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `v-preempt-null-one-20261003/guests/0/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `v-preempt-null-one-20261003/whole-forms.tsv`: counts.kind.module_asm=15527
- `v-preempt-null-one-20261003/whole-forms.tsv`: counts.kind.asm=32516
- `v-preempt-null-one-20261003/whole-forms.tsv`: counts.kind.intrinsic=4613
- `v-preempt-null-one-20261003/machine-table.tsv`: counts.call_kind.call=563
- `v-preempt-null-one-20261003/machine-table.tsv`: counts.call_kind.callbr=11
- `v-preempt-null-one-20261003/machine-table.tsv`: counts.call_kind.module=384

The extract contains 13,111 observation/field/table rows from 9 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 75 regular files and read 49 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

CSV extracts: [v-preempt-null-one-20261003.tar.gz.001.csv](v-preempt-null-one-20261003.tar.gz.001.csv), [v-preempt-null-one-20261003.tar.gz.002.csv](v-preempt-null-one-20261003.tar.gz.002.csv).
