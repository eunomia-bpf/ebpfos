# v-tsc-committed-control989-20261003.tar.gz

Recorded 2026-10-10 from `results/v-tsc-committed-control989-20261003.tar.gz`. Run date 2026-10-03 (name); lane V; stored allocation 36,790,272 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Raw objects, coverage and KVM guest logs are in
> `results/v-tsc-committed-control989-20261003/` and
> `results/v-tsc-candidate989-20261003/`. `update_rq_clock` advanced from
> "sleepable within non-preemptible region" to an invalid variable offset into
> a typed `cyc2ns` per-CPU pointer, but still failed verification. The one
> fewer BPF object was `down_read_trylock`, whose full candidate compilation
> reported `llvm_error`; the same candidate compiled that function in an
> isolated rerun at `results/v-tsc-downread-repro-20261003/`. I cannot
> attribute that intermittent compiler result to the TSC rule. **Admissions
> changed by zero.** The trial was discarded; it made no change to composed
> KVM execution. The eight non-`__SCT__` missing-BTF first failures named in
> the 999-function audit below remain the same eight functions and symbols in
> both 989-function arms.

Recorded command/input/tool observations:

- `v-tsc-committed-control989-20261003/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #2 SMP PREEMPT Sat Oct  3 22:21:38 UTC 2026
- `v-tsc-committed-control989-20261003/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #2 SMP PREEMPT Sat Oct  3 22:21:38 UTC 2026
- `v-tsc-committed-control989-20261003/guests/2/guest.log`: Booting from ROM...Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #2 SMP PREEMPT Sat Oct  3 22:21:38 UTC 2026

Observed results (source statements, including failed attempts):

- `v-tsc-committed-control989-20261003/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `v-tsc-committed-control989-20261003/guests/0/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `v-tsc-committed-control989-20261003/whole-forms.tsv`: counts.kind.module_asm=16107
- `v-tsc-committed-control989-20261003/whole-forms.tsv`: counts.kind.asm=32545
- `v-tsc-committed-control989-20261003/whole-forms.tsv`: counts.kind.intrinsic=4615
- `v-tsc-committed-control989-20261003/machine-table.tsv`: counts.call_kind.call=563
- `v-tsc-committed-control989-20261003/machine-table.tsv`: counts.call_kind.callbr=11
- `v-tsc-committed-control989-20261003/machine-table.tsv`: counts.call_kind.module=384

The extract contains 33,701 observation/field/table rows from 12 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 329 regular files and read 45 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- v-tsc-committed-control989-20261003/audit/counts.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [v-tsc-committed-control989-20261003.tar.gz.001.csv](v-tsc-committed-control989-20261003.tar.gz.001.csv), [v-tsc-committed-control989-20261003.tar.gz.002.csv](v-tsc-committed-control989-20261003.tar.gz.002.csv), [v-tsc-committed-control989-20261003.tar.gz.003.csv](v-tsc-committed-control989-20261003.tar.gz.003.csv), [v-tsc-committed-control989-20261003.tar.gz.004.csv](v-tsc-committed-control989-20261003.tar.gz.004.csv).
