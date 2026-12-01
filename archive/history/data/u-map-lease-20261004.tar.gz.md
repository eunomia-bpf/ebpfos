# u-map-lease-20261004.tar.gz

Recorded 2026-10-10 from `results/u-map-lease-20261004.tar.gz`. Run date 2026-10-04 (name); workstream U; stored allocation 3,809,280 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/u-imports/MAP-LEASE.md](../../archive/experiments/u-imports/MAP-LEASE.md):

> The loader change adds **0 compiled / 15 admitted** functions, with no
> lost admissions. The 15 gains include `pcpu_alloc_noprof`, `vm_brk_flags`,
> and six allocator functions. The other former lease cases reach later
> stock-verifier or import barriers. A preceding 20-object focused KVM run
> admitted 12 with the new loader versus zero with the old loader; the full
> paired result is the claim above. Raw guest logs, both decision tables,
> archive hashes, and build logs are under `results/u-map-lease-20261004/`.

Recorded command/input/tool observations:

- `u-map-lease-20261004/full-frozen-control/guest-6/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Sun Oct  4 11:32:09 UTC 2026
- `u-map-lease-20261004/full-frozen-control/guest-5/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Sun Oct  4 11:32:09 UTC 2026
- `u-map-lease-20261004/full-frozen-control/guest-3/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Sun Oct  4 11:32:09 UTC 2026

Observed results (source statements, including failed attempts):

- `u-map-lease-20261004/focused-cut/coverage.tsv`: counts.first_failure.verifier_reject=20
- `u-map-lease-20261004/full-frozen-control/guest-6/guest.log`: OPEN_FAIL -95
- `u-map-lease-20261004/focused-cut/coverage.tsv`: rows=20
- `u-map-lease-20261004/focused-cut/coverage.tsv`: numeric.internal_calls.count=20
- `u-map-lease-20261004/full-baseline/guest-2/guest.log`: calling kernel function free_percpu is not allowed
- `u-map-lease-20261004/full-baseline/guest-2/guest.log`: processed 44 insns (limit 1000000) max_states_per_insn 0 total_states 4 peak_states 4 mark_read 0
- `u-map-lease-20261004/full-baseline/guest-2/guest.log`: Kernel panic - not syncing: Attempted to kill init! exitcode=0x00000100

The extract contains 57,367 observation/field/table rows from 42 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 224 regular files and read 195 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Reader inspection version: 7.

CSV extracts: [u-map-lease-20261004.tar.gz.001.csv](u-map-lease-20261004.tar.gz.001.csv), [u-map-lease-20261004.tar.gz.002.csv](u-map-lease-20261004.tar.gz.002.csv), [u-map-lease-20261004.tar.gz.003.csv](u-map-lease-20261004.tar.gz.003.csv), [u-map-lease-20261004.tar.gz.004.csv](u-map-lease-20261004.tar.gz.004.csv), [u-map-lease-20261004.tar.gz.005.csv](u-map-lease-20261004.tar.gz.005.csv), [u-map-lease-20261004.tar.gz.006.csv](u-map-lease-20261004.tar.gz.006.csv), [u-map-lease-20261004.tar.gz.007.csv](u-map-lease-20261004.tar.gz.007.csv).
