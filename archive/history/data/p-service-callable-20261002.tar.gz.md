# p-service-callable-20261002.tar.gz

Recorded 2026-10-10 from `results/p-service-callable-20261002.tar.gz`. Run date 2026-10-02 (name); workstream P; stored allocation 6,565,888 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/retired-archive/experiments/p-planner/import-callable/service-summary.md](../../../docs/history/retired-archive/experiments/p-planner/import-callable/service-summary.md):

> The guest kernel was `7.1.8-00193-g72237ebe70b9-dirty`, using the saved
> boot image SHA-256
> `0870cd80d1549ef532b569cd56f766138b176ae59986bcb6f8966e839eb1e539`.
> All 17 live guest BTF IDs differ from the planner image IDs. The planner's
> separate exact-image audit found none of the 17 names in its resolved static
> set8 symbols; this KVM run is an independent-image admission screen. It
> does not reject a future typed L1 service or prove that a module could never
> register a callable kfunc. Contract and cut counts are unchanged.
>
> Raw guest serial log, input hashes, initramfs, and per-name ID and verifier
> results are under `results/p-service-callable-20261002/`. Reproduce:
>
> ```sh
> sh archive/experiments/p-planner/import-callable/run-kvm.sh \
>   results/p-service-callable-20261002 \
>   results/p-kop-20261001/round16-pause/bzImage \
>   results/p-service-btf-20261002/service-btf.tsv
> ```

Recorded command/input/tool observations:

- `p-service-callable-20261002/guest.log`: [    0.000000] Linux version 7.1.8-00193-g72237ebe70b9-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #65 SMP PREEMPT_DYNAMIC Thu Oct  1 23:04:35 UTC 2026

Observed results (source statements, including failed attempts):

- `p-service-callable-20261002/guest.log`: calling kernel function __init_waitqueue_head is not allowed
- `p-service-callable-20261002/guest.log`: calling kernel function __wake_up is not allowed
- `p-service-callable-20261002/qemu-exit-code.txt`: 1
- `p-service-callable-20261002/guest.log`: [    2.070933] kwatchdog (70) used greatest stack depth: 15584 bytes left
- `p-service-callable-20261002/guest.log`: [    2.137248] i2c i2c-0: Memory type 0x07 not supported yet, not instantiating SPD
- `p-service-callable-20261002/id-compare.tsv`: rows=17
- `p-service-callable-20261002.tar.gz:artifact-counts`: regular_files=17
- `p-service-callable-20261002.tar.gz:artifact-counts`: member_bytes=10139032

The extract contains 176 observation/field/table rows from 2 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 17 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-service-callable-20261002.tar.gz.001.csv](p-service-callable-20261002.tar.gz.001.csv).
