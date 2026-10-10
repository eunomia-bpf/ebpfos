# r-percpu-write8-20261003.tar.gz

Recorded 2026-10-10 from `results/r-percpu-write8-20261003.tar.gz`. Run date 2026-10-03 (name); lane R; stored allocation 12,288 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/percpu-write8-metric.md](../../../docs/history/runtime-before-end-state/percpu-write8-metric.md):

> Raw candidate coverage and full guest log:
> `results/r-percpu-write8-20261003/candidate/`. The guest records four CPUs,
> `F_GUEST_END`, QEMU exit 0, Linux 7.1.8's unchanged stock verifier, and
> matching bzImage SHA-256
> `1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`.
> The linked IR and image were reused; no kernel build or image copy was made.
> Clang/LLVM is Ubuntu 18.1.3. Intermediate IR and the guest initramfs stayed
> outside `results/` and are disposable. Synthetic-entry admission and arena
> isolation do not establish live replacement or verifier success.

Recorded command/input/tool observations:

- `r-percpu-write8-20261003/candidate/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026

Observed results (source statements, including failed attempts):

- `r-percpu-write8-20261003/candidate/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `r-percpu-write8-20261003/candidate/guests/0/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `r-percpu-write8-20261003/candidate/guests/0/qemu-exit-code.txt`: 0
- `r-percpu-write8-20261003/candidate/coverage.tsv`: numeric.internal_calls.count=3
- `r-percpu-write8-20261003/candidate/coverage.tsv`: numeric.donor_calls.count=3
- `r-percpu-write8-20261003/candidate/coverage.tsv`: numeric.indirect_calls.count=3

The extract contains 124 observation/field/table rows from 2 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 6 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

CSV extracts: [r-percpu-write8-20261003.tar.gz.001.csv](r-percpu-write8-20261003.tar.gz.001.csv).
