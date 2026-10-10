# i-indirect-20261004.tar.gz

Recorded 2026-10-10 from `results/i-indirect-20261004.tar.gz`. Run date 2026-10-04 (name); lane I; stored allocation 14,602,240 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md](../../../docs/history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md):

> Reachable adapter catalogs now travel on call instructions. The frozen splitter preserves
> that metadata, so actual extracted units generate live-key adapters for
> trampoline candidates instead of importing assembler trampolines. The diagnostic
> explicitly drops the custom named inventory and still checks both host execution
> and BPF codegen, including a transitive relay adapter; raw
> `results/i-indirect-20261004/host-extracted-query-test.log`. Each site carries the
> complete reachable adapter graph rather than unrelated whole-LTO catalogs.
> Native source identity
> comparisons remain against the supplied Linux addresses. Recursive candidate
> graphs remain explicit direct calls for the stock verifier.

Recorded command/input/tool observations:

- `i-indirect-20261004/fixture-extracted-query-kvm/guest.log`: Booting from ROM...[    0.000000] Linux version 7.1.8-00253-ge2aef8187f19-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #85 SMP PREEMPT_DYNAMIC Sat Oct  3 20:06:34 UTC 2026
- `i-indirect-20261004/step10/after-kvm/guest.log`: [    0.000000] Linux version 7.1.8-00253-ge2aef8187f19-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #85 SMP PREEMPT_DYNAMIC Sat Oct  3 20:06:34 UTC 2026
- `i-indirect-20261004/step10/before-final-kvm/guest.log`: [    0.000000] Linux version 7.1.8-00253-ge2aef8187f19-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #85 SMP PREEMPT_DYNAMIC Sat Oct  3 20:06:34 UTC 2026

Observed results (source statements, including failed attempts):

- `i-indirect-20261004/step10/current-canonical/indirect-candidates.log`: indirect_candidates	__traceiter_x86_fpu_xstate_check_failed	263	533	type
- `i-indirect-20261004/step10/current-canonical/indirect-candidates.log`: indirect_candidates	__do_trace_x86_fpu_xstate_check_failed	277	965	static:__SCK__tp_func_x86_fpu_xstate_check_failed:type
- `i-indirect-20261004/diagnostic-inputs.json`: tools/componentizer/indirect/pass.cpp=67c485c329f473b01bebef80934f0820f6c8a86f03abdc84151a2094fb0209bb
- `i-indirect-20261004/fixture-extracted-query-kvm/guest.log`: [    0.023421] Unknown kernel command line parameters "nokaslr", will be passed to user space.
- `i-indirect-20261004/fixture-extracted-query-kvm/guest.log`: [    1.221891] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `i-indirect-20261004.tar.gz:artifact-counts`: member_bytes=42744362
- `i-indirect-20261004.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=15
- `i-indirect-20261004.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=13

The extract contains 33,401 observation/field/table rows from 18 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 236 regular files and read 150 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- i-indirect-20261004/step10/current-canonical/candidate-sizes.tsv: no unambiguous named header; cells retained by position, column meanings need review
- i-indirect-20261004/step7/fixture-exports.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [i-indirect-20261004.tar.gz.001.csv](i-indirect-20261004.tar.gz.001.csv), [i-indirect-20261004.tar.gz.002.csv](i-indirect-20261004.tar.gz.002.csv), [i-indirect-20261004.tar.gz.003.csv](i-indirect-20261004.tar.gz.003.csv), [i-indirect-20261004.tar.gz.004.csv](i-indirect-20261004.tar.gz.004.csv).
