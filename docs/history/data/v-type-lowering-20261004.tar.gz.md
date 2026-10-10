# v-type-lowering-20261004.tar.gz

Recorded 2026-10-10 from `results/v-type-lowering-20261004.tar.gz`. Run date 2026-10-04 (name); lane V; stored allocation 125,657,088 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-06-implementation-before-end-state.md](../../../docs/history/2026-10-06-implementation-before-end-state.md):

> # Implementation TODO
>
> The one current TODO. Architecture: `design.md`. Abandoned paths:
> `history/2026-10-01-abandoned-paths.md`.
> Raw evidence goes under `results/<run>/` (untracked).
>
> ## Goal
>
> Fully automatic compilation of existing kernel code into eBPF components that
> run on the stock verifier and take over live objects. Main metric: of the
> kernel functions a BusyBox run executes (one canonical matching-image set,
> `experiments/m2-busybox-set/STATUS.md`), how many run composed in KVM in
> place of their native version with output identical to native. Compiled and
> verifier-admitted counts are supporting numbers. Each function is its own
> unit: callees that exist natively are imports (compiled export when
> available, otherwise a counted native call), so progress accumulates per
> function instead of per call tree. Canonical inputs live on the PVC, never
> under `/tmp`. Admission comes from static proof by the stock verifier: type
> information our lowering loses is carried or recovered from BTF. Runtime
> checks are not a main path; any runtime-checked fallback is explicit, counted
> apart from verified functions, and falls back to native on failure instead of
> returning substitute values.
>
> ## Current numbers (2026-10-04)
>
> - V's fresh pinned-image reload (2026-10-05, compiler form integration
>   `81e40e4b`): **891 compiled / 221 admitted programs**, zero verdict changes
>   against the normalized source-audited selection; 222 previously included
>   an empty object. First rejection classes **(a)/(b)/(c) 101/56/51 [context excerpt ends]

Recorded command/input/tool observations:

- `v-type-lowering-20261004/dispatch/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `v-type-lowering-20261004/dispatch/work/18325/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/v-type-lowering-20261004/dispatch/work/18325/optimized.bc -o /workspaces/repository/results/v-type-lowering-20261004/dispatch/objects/18325.o
- `v-type-lowering-20261004/dispatch/work/5477/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/v-type-lowering-20261004/dispatch/work/5477/optimized.bc -o /workspaces/repository/results/v-type-lowering-20261004/dispatch/objects/5477.o

Observed results (source statements, including failed attempts):

- `v-type-lowering-20261004/dispatch/indirect-candidates.log`: indirect_candidates	__traceiter_x86_fpu_xstate_check_failed	263	533	type
- `v-type-lowering-20261004/dispatch/indirect-candidates.log`: indirect_candidates	__do_trace_x86_fpu_xstate_check_failed	277	965	static:__SCK__tp_func_x86_fpu_xstate_check_failed:type
- `v-type-lowering-20261004/pinned-btf-vars.txt`: ebpfos_function_result
- `v-type-lowering-20261004.tar.gz:artifact-counts`: member_bytes=1053302049
- `v-type-lowering-20261004.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=31
- `v-type-lowering-20261004.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=159

The extract contains 74,474 observation/field/table rows from 58 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 3,198 regular files and read 2,909 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- v-type-lowering-20261004/referenced-globals.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-type-lowering-20261004.tar.gz.001.csv](v-type-lowering-20261004.tar.gz.001.csv), [v-type-lowering-20261004.tar.gz.002.csv](v-type-lowering-20261004.tar.gz.002.csv), [v-type-lowering-20261004.tar.gz.003.csv](v-type-lowering-20261004.tar.gz.003.csv), [v-type-lowering-20261004.tar.gz.004.csv](v-type-lowering-20261004.tar.gz.004.csv), [v-type-lowering-20261004.tar.gz.005.csv](v-type-lowering-20261004.tar.gz.005.csv), [v-type-lowering-20261004.tar.gz.006.csv](v-type-lowering-20261004.tar.gz.006.csv), [v-type-lowering-20261004.tar.gz.007.csv](v-type-lowering-20261004.tar.gz.007.csv), [v-type-lowering-20261004.tar.gz.008.csv](v-type-lowering-20261004.tar.gz.008.csv).
