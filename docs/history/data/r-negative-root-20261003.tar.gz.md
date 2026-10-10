# r-negative-root-20261003.tar.gz

Recorded 2026-10-10 from `results/r-negative-root-20261003.tar.gz`. Run date 2026-10-03 (name); lane R; stored allocation 856,064 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/negative-pointer-graph-metric.md](../../../docs/history/runtime-before-end-state/negative-pointer-graph-metric.md):

> Raw full coverage and all guest logs are in
> `results/r-negative-root-20261003/full/`; the two-root control is in
> `results/r-negative-root-20261003/control-pair/`. Each candidate guest
> records four CPUs, `F_GUEST_END`, QEMU exit 0, Linux 7.1.8's unchanged stock
> verifier, and matching bzImage SHA-256
> `1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`.
> Compilation used Ubuntu Clang/LLVM 18.1.3. The linked IR and bzImage were
> reused; no kernel rebuild or image copy occurred. Intermediate IR and guest
> initramfs stayed outside `results/` and are disposable.

Recorded command/input/tool observations:

- `r-negative-root-20261003/control-pair/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026
- `r-negative-root-20261003/work/4302/control-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/r-negative-root/control-pair/work/4302/abi.bc -o /workspaces/repository/.build/r-negative-root/control-pair/objects/4302.o

Observed results (source statements, including failed attempts):

- `r-negative-root-20261003/control-pair/guests/0/guest.log`: tsc: Fast TSC calibration failed
- `r-negative-root-20261003/control-pair/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `r-negative-root-20261003/control-pair/guests/0/qemu-exit-code.txt`: 0
- `r-negative-root-20261003/full/coverage.tsv`: numeric.internal_calls.count=993
- `r-negative-root-20261003/full/coverage.tsv`: numeric.donor_calls.count=993
- `r-negative-root-20261003/full/coverage.tsv`: numeric.indirect_calls.count=993

The extract contains 17,937 observation/field/table rows from 7 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 25 regular files and read 19 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- r-negative-root-20261003/full/guests/0/guest.log: 3684404 bytes of text not read
- r-negative-root-20261003/full/guests/1/guest.log: 3929301 bytes of text not read
- r-negative-root-20261003/full/guests/2/guest.log: 2692299 bytes of text not read

CSV extracts: [r-negative-root-20261003.tar.gz.001.csv](r-negative-root-20261003.tar.gz.001.csv), [r-negative-root-20261003.tar.gz.002.csv](r-negative-root-20261003.tar.gz.002.csv).
