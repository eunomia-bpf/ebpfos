# m2-v-static-stack-merged-20261004.tar.gz

Recorded 2026-10-10 from `results/m2-v-static-stack-merged-20261004.tar.gz`. Run date 2026-10-04 (name); workstream M2; stored allocation 2,748,416 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/m2-busybox-f696-round-detail.md](../../../docs/history/m2-busybox-f696-round-detail.md):

> - `1e4cc0c1` best-object selection after the post-Q cut trial, pinned 1,031-function cohort: **890 compiled / 221 stock-verifier admitted** (+2/+0 versus 888/221), with all 890 objects reloaded in nine four-vCPU KVM batches, zero per-root verdict changes and loader SHA-256 `cc0b1e61...`. `alloc_pid` and `mnt_get_write_access` now compile but each fails verifier pointer type; neither uses CR3, so attributable CR3 gain is +0/+0. First failures: verifier_pointer_type=203, libbpf_open_failed=192, unresolved_external_btf=113, unmapped_x86_operation=92, verifier_invalid_access=75, verifier_reject=62, llvm_error=15, verifier_unknown_opcode=13, libbpf_load_failed=11, codegen_failed=9, bpf_return_abi=9, bpf_call_abi=8, backend_select=5, builtin_memcpy=2, entry_failed=1; x86 opcode/section split, 92-root cut hub table; denied native imports: **148 load cases**. Persisted payloads: `/workspaces/canonical/20261004-f696333e3/selected890/`; raw full load: `results/m2-q-cr3-pinned-20261004/selected890-full-load/`. The 221 admitted names are identical to the preceding selection; composed provider count therefore remains **25 (+0)**, with 22 exercised and 817 compiled calls in the latest separate route-image oracle (`results/m2-composed-selected221-20261004/oracle/`). Composition was not rerun after adding the two rejected objects. Arena compat isolates; it does not verify.
> - `463cca4a` selected V static-stack retry on the pinned cut: **890/1031 compiled, 222/ [context excerpt ends]

Recorded command/input/tool observations:

- `m2-v-static-stack-merged-20261004/full-load/guest-6/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `m2-v-static-stack-merged-20261004/full-load/guest-5/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `m2-v-static-stack-merged-20261004/full-load/guest-3/guest.log`: Booting from ROM...Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026

Observed results (source statements, including failed attempts):

- `m2-v-static-stack-merged-20261004/selection/coverage.tsv`: counts.first_failure.unresolved_external_btf=113
- `m2-v-static-stack-merged-20261004/selection/coverage.tsv`: counts.first_failure.unmapped_x86_operation=92
- `m2-v-static-stack-merged-20261004/route-eligibility/unsupported.tsv`: rows=1
- `m2-v-static-stack-merged-20261004/route-eligibility/unsupported.tsv`: counts.reason.slab_alloc_node: expected one BTF FUNC, found 0=1
- `m2-v-static-stack-merged-20261004/route-eligibility/unsupported.tsv`: outcomes[0].reason=slab_alloc_node: expected one BTF FUNC, found 0
- `m2-v-static-stack-merged-20261004/full-load/guest-2/guest.log`: Kernel panic - not syncing: Attempted to kill init! exitcode=0x00000100
- `m2-v-static-stack-merged-20261004.tar.gz:artifact-counts`: regular_files=71
- `m2-v-static-stack-merged-20261004.tar.gz:artifact-counts`: member_bytes=17740666

The extract contains 14,170 observation/field/table rows from 15 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 71 regular files and read 61 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m2-v-static-stack-merged-20261004.tar.gz.001.csv](m2-v-static-stack-merged-20261004.tar.gz.001.csv), [m2-v-static-stack-merged-20261004.tar.gz.002.csv](m2-v-static-stack-merged-20261004.tar.gz.002.csv).
