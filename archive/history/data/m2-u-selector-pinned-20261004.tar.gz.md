# m2-u-selector-pinned-20261004.tar.gz

Recorded 2026-10-10 from `results/m2-u-selector-pinned-20261004.tar.gz`. Run date 2026-10-04 (name); workstream M2; stored allocation 2,678,784 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/m2-busybox-f696-round-detail.md](../../../docs/history/m2-busybox-f696-round-detail.md):

> - `cd66fbfe` combined selected cut, original pinned image: **888/1031 compiled, 221/1031 stock-verifier admitted** (+19/+2 versus the audited 869/219 selection); all 888 compiled objects reloaded in nine four-vCPU KVM batches with zero verdict changes and loader SHA-256 `cc0b1e61...`. First failures: verifier_pointer_type=201, libbpf_open_failed=192, unresolved_external_btf=113, unmapped_x86_operation=92, verifier_invalid_access=75, verifier_reject=62, llvm_error=15, verifier_unknown_opcode=13, libbpf_load_failed=11, codegen_failed=9, bpf_return_abi=9, bpf_call_abi=8, backend_select=5, unmapped_inline_asm=2, builtin_memcpy=2, entry_failed=1; x86 opcode/section split (pushf 33, `.altinstructions` 22, cli 9, `__ex_table` 7, sti 5; two retained legacy forms unclassified), 92-root cut hub table; denied native imports: **147 load cases**. The 28 U target roots add one compile (`memdup_user`) and no admission; other selection gains reflect the combined compiler/loader inputs. Persisted objects and coverage: `/workspaces/canonical/20261004-f696333e3/selected221/`; raw full load: `results/m2-u-provider-pinned-20261004/selected-full-load/`. Fresh separate route-image four-vCPU oracle on this 221-admission selection: **25 substituted (+0), 22 exercised (+0), 817 compiled calls**, 0 fallbacks, 0 native-import calls, byte-identical BusyBox output (`first_divergence=-1`), and 817/45,278 = 1.8044% of traced calls in compiled code (`results/m2-composed-selected221-20261004/oracle/`). The 21 extra BTF-routable names have no [context excerpt ends]

Recorded command/input/tool observations:

- `m2-u-selector-pinned-20261004/full-load/guest-6/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `m2-u-selector-pinned-20261004/full-load/guest-5/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `m2-u-selector-pinned-20261004/full-load/guest-3/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026

Observed results (source statements, including failed attempts):

- `m2-u-selector-pinned-20261004/full-load/guest-6/guest.log`: libbpf: object '12978__unit__cl': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `m2-u-selector-pinned-20261004/full-load/guest-6/guest.log`: libbpf: Error in probe_ldimm64_full_range_off(): Program unexpectedly failed with message: .
- `m2-u-selector-pinned-20261004/full-load/guest-6/qemu-exit-code.txt`: 0
- `m2-u-selector-pinned-20261004/full-load/guest-6/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `m2-u-selector-pinned-20261004/full-load/guest-6/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `m2-u-selector-pinned-20261004/full-load/guest-2/guest.log`: processed 67 insns (limit 1000000) max_states_per_insn 0 total_states 5 peak_states 5 mark_read 0
- `m2-u-selector-pinned-20261004.tar.gz:artifact-counts`: regular_files=66
- `m2-u-selector-pinned-20261004.tar.gz:artifact-counts`: member_bytes=17206742

The extract contains 10,913 observation/field/table rows from 11 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 66 regular files and read 56 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m2-u-selector-pinned-20261004.tar.gz.001.csv](m2-u-selector-pinned-20261004.tar.gz.001.csv), [m2-u-selector-pinned-20261004.tar.gz.002.csv](m2-u-selector-pinned-20261004.tar.gz.002.csv).
