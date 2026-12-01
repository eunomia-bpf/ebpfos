# v-taskpid-fentry-one-20261003.tar.gz

Recorded 2026-10-10 from `results/v-taskpid-fentry-one-20261003.tar.gz`. Run date 2026-10-03 (name); workstream V; stored allocation 3,825,664 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> `mod_node_page_state` first accesses a real field at offset 4160, beyond the
> 4096-byte diagnostic map. An experiment with an 8192-byte map
> (`results/v-pgdat-root8192-one-20261003/`) cleared that bounds error but
> then failed because a loaded per-CPU pointer was scalar; it admitted **0/1**.
> `get_task_pid` with a typed fentry argument cleared its initial scalar access
> but then failed on a native `struct pid` refcount write that the verifier
> correctly permits only as a read
> (`results/v-taskpid-fentry-one-20261003/`, **0/1**). No verifier budget or
> semantic rule was changed. The measured movement from these invalid-access
> trials is **0 compiled and 0 admitted**; no invalid-access compiler rule is
> landed. A live typed pointer binding and a corresponding policy-free write
> operation would need to be established before these source operations could
> run as composed components.

Recorded command/input/tool observations:

- `v-taskpid-fentry-one-20261003/guests/0/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026
- `v-taskpid-fentry-one-20261003/work/3545/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/v-taskpid-fentry-one-20261003/work/3545/optimized.bc -o /workspaces/repository/results/v-taskpid-fentry-one-20261003/objects/3545.o

Observed results (source statements, including failed attempts):

- `v-taskpid-fentry-one-20261003/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `v-taskpid-fentry-one-20261003/guests/0/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `v-taskpid-fentry-one-20261003/whole-forms.tsv`: counts.kind.module_asm=15527
- `v-taskpid-fentry-one-20261003/whole-forms.tsv`: counts.kind.asm=32516
- `v-taskpid-fentry-one-20261003/whole-forms.tsv`: counts.kind.intrinsic=4613
- `v-taskpid-fentry-one-20261003/machine-table.tsv`: counts.call_kind.call=563
- `v-taskpid-fentry-one-20261003/machine-table.tsv`: counts.call_kind.callbr=11
- `v-taskpid-fentry-one-20261003/machine-table.tsv`: counts.call_kind.module=384

The extract contains 13,110 observation/field/table rows from 9 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 75 regular files and read 49 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

CSV extracts: [v-taskpid-fentry-one-20261003.tar.gz.001.csv](v-taskpid-fentry-one-20261003.tar.gz.001.csv), [v-taskpid-fentry-one-20261003.tar.gz.002.csv](v-taskpid-fentry-one-20261003.tar.gz.002.csv).
