# v-wk-regression-check-20261009.tar.gz

Recorded 2026-10-10 from `results/v-wk-regression-check-20261009.tar.gz`. Run date 2026-10-09 (name); lane V; stored allocation 12,845,056 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Regression confirmation raw: `results/v-wk-regression-check-20261009.tar.gz`
> (seven WK objects, exact BTF/LLVM/disassembly, completed WK batch members and
> per-function verdicts, real refcount native/eBPF KVM logs, commands and binaries).
> WK compiler `0c4d4d1c`; no new compiler rule. Native uses canonical image #10;
> eBPF execution uses existing image #108 with KOperations compiled against its
> matching BTF. Canonical eBPF loading independently accepts the refcount body,
> but test execution returns `-524`; that diagnostic is retained. Canonical assets
> are referenced only; the completed build directory is removed.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-wk-regression-check-20261009/writer-differential-run.log`: RuntimeError: bpf KVM did not complete; see raw serial
- `v-wk-regression-check-20261009/differential-run.log`: raise RuntimeError(label + ' failed; see raw log')
- `v-wk-regression-check-20261009/wk-identity.json`: compiler.loop-counts.so=87d2925b66827b7f2bae5f3d089c838d95b340268aa3b6ecad0076d60f54c0cb
- `v-wk-regression-check-20261009/boundary-differential-run.log`: {"entry": "refcount_inc.3570", "paired_cases": 4096, "differences": 0, "distinct_results": 1}
- `v-wk-regression-check-20261009/boundary-edge-differential/bpf-kvm.log`: ADMITTED btf=13 functions=2 globals=2 instructions=48
- `v-wk-regression-check-20261009/boundary-edge-differential/stock-verifier.log`: processed 48 insns (limit 1000000) max_states_per_insn 0 total_states 2 peak_states 2 mark_read 0

The extract contains 1,976 observation/field/table rows from 38 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 268 regular files and read 115 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [v-wk-regression-check-20261009.tar.gz.001.csv](v-wk-regression-check-20261009.tar.gz.001.csv).
