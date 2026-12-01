# m2-composed-selected221-20261004.tar.gz

Recorded 2026-10-10 from `results/m2-composed-selected221-20261004.tar.gz`. Run date 2026-10-04 (name); workstream M2; stored allocation 24,576 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/m2-busybox-f696-round-detail.md](../../../docs/history/m2-busybox-f696-round-detail.md):

> - `cd66fbfe` combined selected cut, original pinned image: **888/1031 compiled, 221/1031 stock-verifier admitted** (+19/+2 versus the audited 869/219 selection); all 888 compiled objects reloaded in nine four-vCPU KVM batches with zero verdict changes and loader SHA-256 `cc0b1e61...`. First failures: verifier_pointer_type=201, libbpf_open_failed=192, unresolved_external_btf=113, unmapped_x86_operation=92, verifier_invalid_access=75, verifier_reject=62, llvm_error=15, verifier_unknown_opcode=13, libbpf_load_failed=11, codegen_failed=9, bpf_return_abi=9, bpf_call_abi=8, backend_select=5, unmapped_inline_asm=2, builtin_memcpy=2, entry_failed=1; x86 opcode/section split (pushf 33, `.altinstructions` 22, cli 9, `__ex_table` 7, sti 5; two retained legacy forms unclassified), 92-root cut hub table; denied native imports: **147 load cases**. The 28 U target roots add one compile (`memdup_user`) and no admission; other selection gains reflect the combined compiler/loader inputs. Persisted objects and coverage: `/workspaces/canonical/20261004-f696333e3/selected221/`; raw full load: `results/m2-u-provider-pinned-20261004/selected-full-load/`. Fresh separate route-image four-vCPU oracle on this 221-admission selection: **25 substituted (+0), 22 exercised (+0), 817 compiled calls**, 0 fallbacks, 0 native-import calls, byte-identical BusyBox output (`first_divergence=-1`), and 817/45,278 = 1.8044% of traced calls in compiled code (`results/m2-composed-selected221-20261004/oracle/`). The 21 extra BTF-routable names have no [context excerpt ends]

Recorded command/input/tool observations:

- `m2-composed-selected221-20261004/oracle/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #13 SMP PREEMPT Sun Oct  4 10:02:33 UTC 2026

Observed results (source statements, including failed attempts):

- `m2-composed-selected221-20261004/oracle/console.log`: COMPOSED_RESULT selected=25 substituted=25 exercised=22 compiled_calls=817 fallbacks=0 native_imports=0 trace_calls=45278 native_trace_calls=38959 share=0.018044 first_divergence=-1
- `m2-composed-selected221-20261004/oracle/console.log`: libbpf: BTF loading error: -EINVAL
- `m2-composed-selected221-20261004/oracle/console.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `m2-composed-selected221-20261004/oracle/console.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `m2-composed-selected221-20261004/eligibility/unsupported.tsv`: outcomes[0].reason=slab_alloc_node: expected one BTF FUNC, found 0
- `m2-composed-selected221-20261004.tar.gz:artifact-counts`: regular_files=8
- `m2-composed-selected221-20261004.tar.gz:artifact-counts`: member_bytes=41073

The extract contains 69 observation/field/table rows from 3 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 8 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m2-composed-selected221-20261004.tar.gz.001.csv](m2-composed-selected221-20261004.tar.gz.001.csv).
