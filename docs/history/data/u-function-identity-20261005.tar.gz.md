# u-function-identity-20261005.tar.gz

Recorded 2026-10-10 from `results/u-function-identity-20261005.tar.gz`. Run date 2026-10-05 (name); lane U; stored allocation 3,051,520 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/u-imports/FUNCTION-IDENTITY.md](../../../experiments/u-imports/FUNCTION-IDENTITY.md):

> Raw evidence: `results/u-function-identity-20261005/` (`build/stock-loads.tsv`
> before, `after3-build/build.tsv`, `after3-build/stock-loads.tsv`, guest logs and
> QEMU command after). The intermediate `after2-build/guest.log` shows the
> duplicate-name BTF failure before the LTO debug-name correction.

Recorded command/input/tool observations:

- `u-function-identity-20261005/after2-build/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Mon Oct  5 08:08:16 UTC 2026
- `u-function-identity-20261005/after2-build/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Mon Oct  5 08:08:16 UTC 2026
- `u-function-identity-20261005/after3-build/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Mon Oct  5 08:08:16 UTC 2026

Observed results (source statements, including failed attempts):

- `u-function-identity-20261005/after3-extract/whole-0.log`: indirect_candidates	__traceiter_x86_fpu_xstate_check_failed	263	388	type
- `u-function-identity-20261005/after3-extract/whole-0.log`: indirect_candidates	__do_trace_x86_fpu_xstate_check_failed	277	740	static:__SCK__tp_func_x86_fpu_xstate_check_failed:type
- `u-function-identity-20261005/baseline-build.tsv`: rows=17
- `u-function-identity-20261005/baseline-build.tsv`: counts.stage.extract=4
- `u-function-identity-20261005/baseline-build.tsv`: counts.stage.built=13
- `u-function-identity-20261005/after2-extract/whole-0.log`: indirect_candidates	tty_ldisc_failto	2934	2	struct.tty_ldisc_ops:2
- `u-function-identity-20261005/after2-extract/whole-0.log`: indirect_candidates	input_pass_values	3613	74	type
- `u-function-identity-20261005/after2-extract/whole-0.log`: indirect_candidates	input_pass_values	3614	74	type

The extract contains 32,767 observation/field/table rows from 93 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 1,552 regular files and read 586 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- u-function-identity-20261005/after2-build/koperation-data/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-function-identity-20261005/after2-build/koperation-data/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-function-identity-20261005/after3-build/koperation-data/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-function-identity-20261005/after3-build/koperation-data/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-function-identity-20261005/after-build/koperation-data/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-function-identity-20261005/after-build/koperation-data/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [u-function-identity-20261005.tar.gz.001.csv](u-function-identity-20261005.tar.gz.001.csv), [u-function-identity-20261005.tar.gz.002.csv](u-function-identity-20261005.tar.gz.002.csv), [u-function-identity-20261005.tar.gz.003.csv](u-function-identity-20261005.tar.gz.003.csv), [u-function-identity-20261005.tar.gz.004.csv](u-function-identity-20261005.tar.gz.004.csv), [u-function-identity-20261005.tar.gz.005.csv](u-function-identity-20261005.tar.gz.005.csv).
