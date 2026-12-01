# q-task-address-20261005.tar.gz

Recorded 2026-10-10 from `results/q-task-address-20261005.tar.gz`. Run date 2026-10-05 (name); workstream Q; stored allocation 6,541,312 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/p-planner/kop-pointer-tags/task-address/README.md](../../archive/experiments/p-planner/kop-pointer-tags/task-address/README.md):

> Final raw execution evidence is under
> `results/q-task-address-20261005/fixture-kvm-final/`; the plugin SHA-256 is
> `98902cd0ce88e96ec03f0b3f735d9f1a0cccf78bfd2d2b61d98caf3c8e6dc072`.
> The reused image SHA-256 is
> `2977faaf2c0bbb4e1af4dc11ccdc8a6fa902ebfd7d3d7c79e457569cec97cb9e`,
> built with Clang/LLVM 18.1.3 and the stock verifier plus the L1 KOperation
> substrate. Both admissions, all CPU/mask comparisons and QEMU exit passed.
> The IR regression also checks that another global is unchanged and ordinary
> pointer offsets retain their typed representation.

Recorded command/input/tool observations:

- `q-task-address-20261005/fixture-kvm/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Mon Oct  5 01:16:38 UTC 2026
- `q-task-address-20261005/fixture-kvm/guest-info-failure.log`: Booting from ROM...
Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Mon Oct  5 01:16:38 UTC 2026
- `q-task-address-20261005/canonical-replay/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026

Observed results (source statements, including failed attempts):

- `q-task-address-20261005/load-pair.log`: control [('assign_work', 'fail', 'verifier_pointer_type'), ('mutex_trylock', 'fail', 'verifier_pointer_type'), ('downgrade_write', 'fail', 'verifier_pointer_type'), ('prep_compound_page', 'pass', ''), ('fdget', 'fail', 'verifier_pointer_type'), ('fdget_raw', 'fail', 'verifier_pointer_type'), ('tty_write_lock', 'fail', 'verifier_pointer_type')]
- `q-task-address-20261005/load-pair.log`: trial [('assign_work', 'fail', 'verifier_pointer_type'), ('mutex_trylock', 'fail', 'verifier_pointer_type'), ('downgrade_write', 'fail', 'verifier_pointer_type'), ('prep_compound_page', 'pass', ''), ('fdget', 'fail', 'verifier_pointer_type'), ('fdget_raw', 'fail', 'verifier_pointer_type'), ('tty_write_lock', 'fail', 'verifier_pointer_type')]
- `q-task-address-20261005/units-functions.tsv`: rows=20895
- `q-task-address-20261005/units-functions.tsv`: numeric.internal_calls.count=20895
- `q-task-address-20261005/units-functions.tsv`: numeric.donor_calls.count=20895
- `q-task-address-20261005.tar.gz:artifact-counts`: member_bytes=34356718
- `q-task-address-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=28
- `q-task-address-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=4

The extract contains 18,018 observation/field/table rows from 38 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 626 regular files and read 551 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [q-task-address-20261005.tar.gz.001.csv](q-task-address-20261005.tar.gz.001.csv), [q-task-address-20261005.tar.gz.002.csv](q-task-address-20261005.tar.gz.002.csv), [q-task-address-20261005.tar.gz.003.csv](q-task-address-20261005.tar.gz.003.csv).
