# r-dead-entry-prune-20261003.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/r-dead-entry-prune-20261003.tar.gz`. Run date 2026-10-03 (name); lane R; stored allocation 2,469,888 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/dead-entry-btf-retry-metric.md](../../../docs/history/runtime-before-end-state/dead-entry-btf-retry-metric.md):

> Image: `.build/s-busybox-counter-fields/bzImage`, SHA-256
> `1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`.
> Compiler: Ubuntu clang/LLVM 18.1.3. Raw paired coverage, compiler diagnostics,
> and 4-vCPU KVM guest output:
> `results/r-dead-entry-prune-20261003/`. The count is stock verifier
> admission for synthetic checked entries, not live BusyBox substitution.

Recorded command/input/tool observations:

- `r-dead-entry-prune-20261003/merged/guests/2.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026
- `r-dead-entry-prune-20261003/candidate/guests/2.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026
- `r-dead-entry-prune-20261003/control/guests/2.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026

Observed results (source statements, including failed attempts):

- `r-dead-entry-prune-20261003/merged/guests/2.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `r-dead-entry-prune-20261003/merged/guests/2.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `r-dead-entry-prune-20261003/merged/guests/2.log.gz`: libbpf: Error in probe_ldimm64_full_range_off(): Program unexpectedly failed with message: .
- `r-dead-entry-prune-20261003/merged/guests/2.log.gz`: OPEN_FAIL -2
- `r-dead-entry-prune-20261003/merged/guests/2.log.gz`: Command line: console=ttyS0 init=/init panic=-1
- `r-dead-entry-prune-20261003/merged/guests/2.log.gz`: Kernel command line: console=ttyS0 init=/init panic=-1
- `r-dead-entry-prune-20261003/merged/guests/2.log.gz`: processed 8 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0
- `r-dead-entry-prune-20261003/control/coverage.tsv`: counts.first_failure.verifier_reject=4
- `r-dead-entry-prune-20261003/control/coverage.tsv`: counts.first_failure.builtin_memcpy=1
- `r-dead-entry-prune-20261003/control/coverage.tsv`: counts.first_failure.bpf_call_abi=2
- `r-dead-entry-prune-20261003/control/coverage.tsv`: numeric.internal_calls.count=993
- `r-dead-entry-prune-20261003/control/coverage.tsv`: numeric.donor_calls.count=993
- `r-dead-entry-prune-20261003/control/coverage.tsv`: numeric.indirect_calls.count=993

The extract contains 51,313 observation/field/table rows from 7 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 27 regular files and read 16 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- r-dead-entry-prune-20261003/merged/guests/0.log.gz: decompressed text exceeds 2000000 bytes bytes of text not read
- r-dead-entry-prune-20261003/merged/guests/1.log.gz: decompressed text exceeds 2000000 bytes bytes of text not read
- r-dead-entry-prune-20261003/candidate/guests/0.log.gz: decompressed text exceeds 2000000 bytes bytes of text not read
- r-dead-entry-prune-20261003/candidate/guests/1.log.gz: decompressed text exceeds 2000000 bytes bytes of text not read
- r-dead-entry-prune-20261003/control/guests/0.log.gz: decompressed text exceeds 2000000 bytes bytes of text not read
- r-dead-entry-prune-20261003/control/guests/1.log.gz: decompressed text exceeds 2000000 bytes bytes of text not read

CSV extracts: [r-dead-entry-prune-20261003.tar.gz.key-001.csv](r-dead-entry-prune-20261003.tar.gz.key-001.csv), [r-dead-entry-prune-20261003.tar.gz.key-002.csv](r-dead-entry-prune-20261003.tar.gz.key-002.csv), [r-dead-entry-prune-20261003.tar.gz.key-003.csv](r-dead-entry-prune-20261003.tar.gz.key-003.csv), [r-dead-entry-prune-20261003.tar.gz.key-004.csv](r-dead-entry-prune-20261003.tar.gz.key-004.csv), [r-dead-entry-prune-20261003.tar.gz.key-005.csv](r-dead-entry-prune-20261003.tar.gz.key-005.csv).
