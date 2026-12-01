# r-callback-route-20261005.tar.gz

Recorded 2026-10-10 from `results/r-callback-route-20261005.tar.gz`. Run date 2026-10-05 (name); workstream R; stored allocation 2,252,800 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/m2-busybox-two-pipeline-20261005.md](../../../docs/history/m2-busybox-two-pipeline-20261005.md):

> - R's later callback route run substituted 30 separately built providers, exercised 27, and ran 1,128/55,025 traced calls compiled (2.0500%), with matching output, zero fallback/import calls and guest exit 0. Raw: `results/r-callback-route-20261005/matching-final/`; image `edca11712467dd8e910454b6f3c04a1e45f0b6ab7e0435c9821d39cb45aa8194`. This was still two pipelines.
> - M2's last legacy route run substituted 28, exercised 25, and ran 768/54,133 traced calls compiled (1.4187%), with matching output, zero fallback/import calls and guest exit 0. Raw: `results/m2-probe-debug-20261005/composed/`.
> - The interrupted legacy census is incomplete: its last checkpoint has 700/1,031 rows, 494 compiler passes, and no guest admission batches. No full-set result is assigned. Raw: `results/m2-probe-debug-20261005/cut/`. Eighty early emitted objects lost BTF because LLVM reported `DICompileUnit not listed in llvm.dbg.cu`; the line normalizer then rejected the absent `.BTF.ext`. Unverified census runner/recovery edits were reverted at the plan change.
> - The retained MC form-probe repair supplies a debug compile unit for typed effect declarations. Regression passes, all 580 inventory forms finish, and all old completed-prefix verdicts are unchanged. These are host diagnostics, not admissions. Raw: `results/m2-probe-debug-20261005/{test-mc-probe-debug.log,cut/full-output.tsv}`. Both host BTF readers also build with the updated field-access API; all 16 pinned KOperation IDs match.
> - The remaining legacy runner include-order fix is retained: `linux/bpf.h` precedes libbpf so its field-access type [context excerpt ends]

Recorded command/input/tool observations:

- `r-callback-route-20261005/matching-all/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #15 SMP PREEMPT Mon Oct  5 00:41:26 UTC 2026
- `r-callback-route-20261005/matching-final/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #15 SMP PREEMPT Mon Oct  5 00:41:26 UTC 2026
- `r-callback-route-20261005/all-available/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #14 SMP PREEMPT Sun Oct  4 22:34:48 UTC 2026

Observed results (source statements, including failed attempts):

- `r-callback-route-20261005/all-available-run.log`: COMPOSED_RESULT selected=183 substituted=28 exercised=26 compiled_calls=1962 fallbacks=0 native_imports=0 trace_calls=54153 native_trace_calls=39379 share=0.036231 first_divergence=-1
- `r-callback-route-20261005/all-available-run.log`: COMPOSED_FAIL divergence, incomplete admission, or no compiled calls
- `r-callback-route-20261005/all-available-run.log`: processed 29 insns (limit 1000000) max_states_per_insn 0 total_states 3 peak_states 3 mark_read 0
- `r-callback-route-20261005/build.tsv`: outcomes[75].failure=ValueError: crng_fast_key_erasure: BTF has 4 arguments; lowered source has 3
- `r-callback-route-20261005/build.tsv`: outcomes[76].status=built
- `r-callback-route-20261005/build.tsv`: outcomes[76].failure=

The extract contains 4,231 observation/field/table rows from 6 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 87 regular files and read 76 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [r-callback-route-20261005.tar.gz.001.csv](r-callback-route-20261005.tar.gz.001.csv).
