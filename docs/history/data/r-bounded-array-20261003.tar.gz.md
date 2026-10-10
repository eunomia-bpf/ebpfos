# r-bounded-array-20261003.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/r-bounded-array-20261003.tar.gz`. Run date 2026-10-03 (name); lane R; stored allocation 1,605,632 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/bounded-array-graph-metric.md](../../../docs/history/runtime-before-end-state/bounded-array-graph-metric.md):

> Raw coverage, delta, and compressed guest logs:
> `results/r-bounded-array-20261003/`. All six real four-vCPU KVM guests reached
> `F_GUEST_END`, exited 0, and used the same bzImage SHA-256
> `1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`.
> The verifier is stock Linux 7.1.8; compilation used Clang/LLVM 18.1.3.
> The admitted case reports `PROGRAM f_probe_entry PASS` and `LOAD_RESULT 0`.
> Host graph tests verify the source body remains intact and an out-of-bounds
> array index falls back. Arena compat isolation is not verification.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `r-bounded-array-20261003/control-shared/coverage.tsv`: counts.first_failure.unmapped_x86_operation=724
- `r-bounded-array-20261003/control-shared/coverage.tsv`: counts.first_failure.unresolved_external_btf=64
- `r-bounded-array-20261003/control-shared/coverage.tsv`: counts.first_failure.verifier_pointer_type=43
- `r-bounded-array-20261003/control-shared/coverage.tsv`: counts.first_failure.=68
- `r-bounded-array-20261003/control-shared/guests/0/qemu-exit-code.txt`: 0
- `r-bounded-array-20261003/control-shared/guests/1/qemu-exit-code.txt`: 0
- `r-bounded-array-20261003/control-shared/guests/2/qemu-exit-code.txt`: 0
- `r-bounded-array-20261003/candidate-shared/coverage.tsv`: counts.first_failure.bpf_call_abi=2
- `r-bounded-array-20261003/candidate-shared/coverage.tsv`: numeric.internal_calls.count=993
- `r-bounded-array-20261003/candidate-shared/coverage.tsv`: numeric.donor_calls.count=993
- `r-bounded-array-20261003/candidate-shared/coverage.tsv`: numeric.indirect_calls.count=993
- `r-bounded-array-20261003/compile-and-load.log`: DONE control-shared compiled= 220 verified= 68
- `r-bounded-array-20261003/compile-and-load.log`: DONE candidate-shared compiled= 220 verified= 69

The extract contains 35,706 observation/field/table rows from 11 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 35 regular files and read 28 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- r-bounded-array-20261003/control-shared/guests/0/guest.log.gz: decompressed text exceeds 2000000 bytes bytes of text not read
- r-bounded-array-20261003/control-shared/guests/1/guest.log.gz: decompressed text exceeds 2000000 bytes bytes of text not read
- r-bounded-array-20261003/control-shared/guests/2/guest.log.gz: decompressed text exceeds 2000000 bytes bytes of text not read
- r-bounded-array-20261003/candidate-shared/guests/0/guest.log.gz: decompressed text exceeds 2000000 bytes bytes of text not read
- r-bounded-array-20261003/candidate-shared/guests/1/guest.log.gz: decompressed text exceeds 2000000 bytes bytes of text not read
- r-bounded-array-20261003/candidate-shared/guests/2/guest.log.gz: decompressed text exceeds 2000000 bytes bytes of text not read

CSV extracts: [r-bounded-array-20261003.tar.gz.key-001.csv](r-bounded-array-20261003.tar.gz.key-001.csv), [r-bounded-array-20261003.tar.gz.key-002.csv](r-bounded-array-20261003.tar.gz.key-002.csv), [r-bounded-array-20261003.tar.gz.key-003.csv](r-bounded-array-20261003.tar.gz.key-003.csv), [r-bounded-array-20261003.tar.gz.key-004.csv](r-bounded-array-20261003.tar.gz.key-004.csv).
