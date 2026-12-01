# u-provider-bind-20261006.tar.gz

Recorded 2026-10-10 from `results/u-provider-bind-20261006.tar.gz`. Run date 2026-10-06 (name); workstream U; stored allocation 5,353,472 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/u-imports/PROVIDER-DEPENDENCIES.md](../../archive/experiments/u-imports/PROVIDER-DEPENDENCIES.md):

> Raw build, stock-load, composed guest and per-root reports:
> `results/u-provider-bind-20261006.tar.gz`. Compiler identities are the frozen
> config and split source/binary hashes in `inputs.json`; the reporter's shared
> checkout revision is not the identity of every frozen compiler pass. This
> does not update the newer 992-root canonical baseline. Static source linking
> is not a call between independently loaded components; arena compat isolates,
> not verifies. Next: typed/trusted native arguments and the remaining lifetime
> and effect contracts, followed by container provenance.

Recorded command/input/tool observations:

- `u-provider-bind-20261006/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Tue Oct  6 11:08:05 UTC 2026
- `u-provider-bind-20261006/composed/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Tue Oct  6 11:08:05 UTC 2026
- `u-provider-bind-20261006/composed/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Tue Oct  6 11:08:05 UTC 2026

Observed results (source statements, including failed attempts):

- `u-provider-bind-20261006/composed/guest-wire.log`: COMPOSED_RESULT substituted=23 exercised=21 compiled_calls=5572 fallbacks=0 first_divergence=-1
- `u-provider-bind-20261006/composed/guest.log`: COMPOSED_RESULT substituted=23 exercised=21 compiled_calls=5572 fallbacks=0 first_divergence=-1
- `u-provider-bind-20261006/4687-program-entry.json`: account_process_tick.argument_words=2
- `u-provider-bind-20261006/4687-program-entry.json`: account_process_tick.attach_btf_id=29147
- `u-provider-bind-20261006/4687-program-entry.json`: account_process_tick.entry=ebpfos_program
- `u-provider-bind-20261006/cut/functions.tsv`: numeric.donor_calls.count=20962
- `u-provider-bind-20261006/cut/functions.tsv`: numeric.indirect_calls.count=20962
- `u-provider-bind-20261006/cut/bindings.tsv`: rows=41895

The extract contains 76,796 observation/field/table rows from 1748 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 3,708 regular files and read 1,760 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [u-provider-bind-20261006.tar.gz.001.csv](u-provider-bind-20261006.tar.gz.001.csv), [u-provider-bind-20261006.tar.gz.002.csv](u-provider-bind-20261006.tar.gz.002.csv), [u-provider-bind-20261006.tar.gz.003.csv](u-provider-bind-20261006.tar.gz.003.csv), [u-provider-bind-20261006.tar.gz.004.csv](u-provider-bind-20261006.tar.gz.004.csv), [u-provider-bind-20261006.tar.gz.005.csv](u-provider-bind-20261006.tar.gz.005.csv), [u-provider-bind-20261006.tar.gz.006.csv](u-provider-bind-20261006.tar.gz.006.csv), [u-provider-bind-20261006.tar.gz.007.csv](u-provider-bind-20261006.tar.gz.007.csv), [u-provider-bind-20261006.tar.gz.008.csv](u-provider-bind-20261006.tar.gz.008.csv).
